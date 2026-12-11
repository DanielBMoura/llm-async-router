# LLM Async Router & Benchmark API

API assíncrona em Python para orquestração de múltiplos provedores de LLMs, focada em **alta disponibilidade (fallback resiliente)**, **otimização de custo e latência (benchmark paralelo)**, **streaming em tempo real (SSE)** e **persistência de histórico em PostgreSQL**.

---

## Problema Resolvido

Em aplicações de Inteligência Artificial em produção, depender de um único provedor de modelo (como apenas Gemini, OpenAI ou Anthropic) cria um ponto único de falha sujeito a *rate limits*, oscilações de latência e indisponibilidades. Além disso, equipes precisam medir objetivamente qual modelo entrega o melhor equilíbrio entre tempo de resposta e custo para cada caso de uso.

Este projeto implementa uma camada de roteamento desacoplada que:
1. **Garante continuidade de serviço** acionando modelos alternativos automaticamente quando o provedor principal falha.
2. **Compara provedores em paralelo** sem bloquear o servidor, calculando custo estimado e ordenando por latência.
3. **Entrega respostas em tempo real** token a token para interfaces modernas.
4. **Audita todas as execuções** salvando prompts, modelos utilizados, status, latência e custos em um banco de dados relacional.

---

## Arquitetura do Projeto

A aplicação segue uma **Arquitetura em Camadas (*Layered Architecture*)** com separação estrita de responsabilidades:

```text
llm-async-router/
├── app/
│   ├── api/
│   │   ├── dependencies.py   # Injeção de dependências e autenticação via X-API-Key
│   │   └── routes.py         # Endpoints REST (/health, /chat, /benchmark, /historico) e SSE
│   ├── db/
│   │   ├── database.py       # Engine assíncrona (SQLAlchemy + asyncpg) e sessão
│   │   └── models.py         # Modelo ORM da tabela historico_chamadas
│   ├── schemas/
│   │   └── llm.py            # Contratos rígidos de entrada e saída (Pydantic v2)
│   ├── services/
│   │   └── router_engine.py  # Motor assíncrono de roteamento, fallback, benchmark e streaming
│   ├── config.py             # Gerenciamento tipado de variáveis de ambiente (.env)
│   └── main.py               # Inicialização do FastAPI e criação automática de tabelas (lifespan)
├── Dockerfile                # Empacotamento otimizado com Python 3.12-slim e uv
├── docker-compose.yml        # Orquestração da API + Banco PostgreSQL 16 com volume persistente
├── .dockerignore             # Filtro de arquivos locais e segredos para o build Docker
├── .env.example              # Contrato das variáveis de ambiente necessárias
├── .gitignore                # Arquivos ignorados pelo controle de versão
└── pyproject.toml            # Dependências e metadados gerenciados via uv
```

---

## Funcionalidades Principais

- **Fallback Resiliente (`POST /chat`):** Executa chamadas seguindo uma fila de prioridade sem duplicatas (`dict.fromkeys`). Em caso de `TimeoutError`, `ConnectionError` ou modelo indisponível, aciona automaticamente o próximo provedor da lista e registra o resultado no PostgreSQL.
- **Streaming em Tempo Real (`POST /chat/stream`):** Utiliza geradores assíncronos (`async def` + `yield`) e `StreamingResponse` (`text/event-stream`) para transmitir a resposta progressivamente via *Server-Sent Events (SSE)*.
- **Benchmark Paralelo (`POST /benchmark`):** Dispara o mesmo prompt simultaneamente para múltiplos modelos utilizando `asyncio.gather`, filtra respostas válidas, calcula o custo estimado e retorna um ranking ordenado pela menor latência.
- **Histórico Persistente (`GET /historico`):** Consulta os registros de execução armazenados no PostgreSQL com suporte a paginação via parâmetro `limite`.
- **Segurança & Validação Estrita:** Proteção de endpoints via cabeçalho `X-API-Key` (`Security` + `Depends`) e validação de payloads/tipos com Pydantic v2.

---

## Stack Tecnológica

- **Linguagem & Gerenciador de Pacotes:** Python 3.12+ e [uv](https://docs.astral.sh/uv/)
- **Framework Web & Servidor ASGI:** FastAPI & Uvicorn
- **Validação & Configurações:** Pydantic v2 & Pydantic Settings
- **Banco de Dados & ORM Assíncrono:** PostgreSQL 16, SQLAlchemy 2.0 (`AsyncSession`) & `asyncpg`
- **Containerização:** Docker & Docker Compose

---

## Como Executar

### Opção 1: Subindo a Stack Completa via Docker (Recomendado)

1. **Clone o repositório e acesse a pasta:**
```bash
git clone https://github.com/SEU-USUARIO/llm-async-router.git
cd llm-async-router
```

2. **Crie o arquivo `.env` a partir do modelo:**
```bash
cp .env.example .env
```

3. **Construa e inicie os contêineres da API e do PostgreSQL:**
```bash
docker compose up --build -d
```

4. **Acesse a documentação interativa (Swagger UI):**
```text
http://127.0.0.1:8000/docs
```

---

### Opção 2: Ambiente Local de Desenvolvimento

1. **Suba apenas o banco PostgreSQL via Docker:**
```bash
docker compose up -d db
```

2. **Configure o `.env` local apontando para `localhost`:**
```env
API_KEY=<SUA_API_KEY>
DATABASE_URL=<SUA_URL_DATABASE>
```

3. **Instale as dependências e inicie o servidor em modo dev:**
```bash
uv sync
uv run fastapi dev app/main.py
```

---

## Documentação dos Endpoints

| Método | Endpoint | Autenticação | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Pública | Verifica se a API está ativa (`{"status": "ok"}`). |
| `POST` | `/chat` | `X-API-Key` | Executa o roteamento com fallback e salva o log no PostgreSQL. |
| `POST` | `/chat/stream` | `X-API-Key` | Retorna a resposta em fluxo contínuo via *Server-Sent Events (SSE)*. |
| `POST` | `/benchmark` | `X-API-Key` | Compara latência e custo de múltiplos modelos em paralelo. |
| `GET` | `/historico` | `X-API-Key` | Lista as últimas chamadas gravadas no banco de dados. |

---

## Exemplos de Requisições (cURL)

### 1. Enviar prompt com fallback (`POST /chat`)
```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Explique o que e um banco relacional", "modelo": "gemini-2.5-flash"}'
```

### 2. Consultar histórico salvo no PostgreSQL (`GET /historico`)
```bash
curl "http://127.0.0.1:8000/historico?limite=5" \
  -H "X-API-Key: <SUA_API_KEY>"
```

### 3. Executar benchmark paralelo (`POST /benchmark`)
```bash
curl -X POST "http://127.0.0.1:8000/benchmark" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Resuma as vantagens da arquitetura assincrona"}'
```

### 4. Receber resposta em streaming (`POST /chat/stream`)
```bash
curl -N -X POST "http://127.0.0.1:8000/chat/stream" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Explique o funcionamento de Server-Sent Events", "modelo": "gemini-2.5-flash"}'
```