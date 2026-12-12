# LLM Async Router

API assíncrona em Python (FastAPI) que demonstra um **roteador de modelos de LLM** com **fallback automático**, **benchmark paralelo**, **streaming via SSE** e **histórico persistido em PostgreSQL**.

> **Nota importante:** os provedores (`gemini-2.5-flash`, `gpt-4o-mini` e `claude-sonnet`) são **simulados**. O projeto não chama nenhuma API real de LLM e, por isso, não precisa de chaves de provedores. Latências, falhas aleatórias e custos são fictícios e servem para demonstrar a arquitetura. A seção [Próximos passos](#próximos-passos) explica como plugar provedores reais.

---

## Sumário

- [Visão geral](#visão-geral)
- [Funcionalidades](#funcionalidades)
- [Stack](#stack)
- [Arquitetura](#arquitetura)
- [Como executar](#como-executar)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Endpoints](#endpoints)
- [Exemplos de uso](#exemplos-de-uso)
- [Como a simulação funciona](#como-a-simulação-funciona)
- [Segurança](#segurança)
- [Próximos passos](#próximos-passos)
- [Autor](#autor)

---

## Visão geral

Depender de um único provedor de LLM cria um ponto único de falha: *rate limits*, lentidão e quedas afetam toda a aplicação. Este projeto implementa uma camada de roteamento que:

1. **Mantém o serviço no ar:** se o modelo escolhido falha, tenta automaticamente o próximo da fila.
2. **Compara modelos em paralelo:** envia o mesmo prompt a todos ao mesmo tempo, com `asyncio.gather`, e ordena o resultado pela menor latência.
3. **Responde em tempo real:** entrega o texto aos poucos, via *Server-Sent Events*.
4. **Audita as execuções:** grava prompt, modelo usado, sucesso, latência e custo no PostgreSQL.

---

## Funcionalidades

- **Fallback (`POST /chat`):** monta uma fila de prioridade sem duplicatas, começando pelo modelo pedido e seguindo por `gemini-2.5-flash`, `gpt-4o-mini` e `claude-sonnet`. A primeira resposta bem-sucedida é devolvida e salva no banco. Se todos falharem, a API responde `503`.
- **Benchmark (`POST /benchmark`):** chama os três modelos ao mesmo tempo, descarta os que falharam e retorna um ranking por latência, com o custo estimado de cada um.
- **Streaming (`POST /chat/stream`):** devolve a resposta palavra por palavra em `text/event-stream`, terminando com `data: [DONE]`.
- **Histórico (`GET /historico`):** lista as últimas chamadas gravadas, da mais recente para a mais antiga, com o limite configurável.
- **Autenticação:** todos os endpoints, exceto `/health`, exigem o cabeçalho `X-API-Key`.
- **Validação:** entradas e saídas tipadas com Pydantic v2.

---

## Stack

| Camada | Tecnologia |
| :--- | :--- |
| Linguagem | Python 3.14 |
| Gerenciador de pacotes | [uv](https://docs.astral.sh/uv/) |
| Framework web | FastAPI |
| Validação e configuração | Pydantic v2 e Pydantic Settings |
| Banco de dados | PostgreSQL 16 |
| ORM assíncrono | SQLAlchemy 2.x (`AsyncSession`) e `asyncpg` |
| Contêineres | Docker e Docker Compose |

---

## Arquitetura

O projeto segue uma arquitetura em camadas:

```text
llm-async-router/
├── app/
│   ├── api/
│   │   ├── dependencies.py   # Autenticação via X-API-Key
│   │   └── routes.py         # Endpoints REST e SSE
│   ├── db/
│   │   ├── database.py       # Engine assíncrona e sessão
│   │   └── models.py         # Tabela historico_chamadas
│   ├── schemas/
│   │   └── llm.py            # Contratos de entrada e saída (Pydantic)
│   ├── services/
│   │   └── router_engine.py  # Roteamento, fallback, benchmark e streaming
│   ├── config.py             # Variáveis de ambiente tipadas
│   └── main.py               # App FastAPI e criação das tabelas na inicialização
├── Dockerfile
├── docker-compose.yml        # API + PostgreSQL 16 com volume persistente
├── .env.example              # Modelo das variáveis de ambiente
└── pyproject.toml            # Dependências (uv)
```

As tabelas são criadas automaticamente na inicialização da aplicação (`Base.metadata.create_all`), então não há etapa de migração.

---

## Como executar

### Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e Docker Compose (para a opção 1)
- [uv](https://docs.astral.sh/uv/) (para a opção 2)

### Opção 1: tudo via Docker (recomendado)

```bash
git clone https://github.com/DanielBMoura/llm-async-router.git
cd llm-async-router
cp .env.example .env
```

Edite o `.env` e troque os placeholders por valores seus (veja [Variáveis de ambiente](#variáveis-de-ambiente)). Depois:

```bash
docker compose up --build -d
```

A documentação interativa (Swagger UI) fica em <http://127.0.0.1:8000/docs>.

Para parar:

```bash
docker compose down        # mantém os dados do banco
docker compose down -v     # apaga também o volume do banco
```

### Opção 2: API local e banco no Docker

1. Suba só o banco:

   ```bash
   docker compose up -d db
   ```

2. No `.env`, use `localhost` na `DATABASE_URL`:

   ```env
   DATABASE_URL=postgresql+asyncpg://USUARIO:SENHA@localhost:5432/NOME_DO_BANCO
   ```

3. Instale as dependências e inicie em modo de desenvolvimento:

   ```bash
   uv sync
   uv run fastapi dev app/main.py
   ```

---

## Variáveis de ambiente

Copie o `.env.example` para `.env` e preencha:

| Variável | Usada por | Descrição |
| :--- | :--- | :--- |
| `API_KEY` | API | Chave exigida no cabeçalho `X-API-Key`. |
| `POSTGRES_USER` | Docker Compose | Usuário do PostgreSQL. |
| `POSTGRES_PASSWORD` | Docker Compose | Senha do PostgreSQL. |
| `POSTGRES_DB` | Docker Compose | Nome do banco. |
| `DATABASE_URL` | API (execução local) | URL de conexão. Formato: `postgresql+asyncpg://USUARIO:SENHA@localhost:5432/NOME_DO_BANCO`. |

No Docker, o Compose monta a `DATABASE_URL` da API sozinho a partir das variáveis `POSTGRES_*`, apontando para o serviço `db`. A `DATABASE_URL` do `.env` só é necessária na execução local (opção 2).

Para gerar uma chave forte:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Endpoints

| Método | Rota | Autenticação | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Não | Verifica se a API está no ar (`{"status": "ok"}`). |
| `POST` | `/chat` | `X-API-Key` | Roteia o prompt com fallback e salva o resultado no banco. |
| `POST` | `/chat/stream` | `X-API-Key` | Resposta em streaming via SSE. |
| `POST` | `/benchmark` | `X-API-Key` | Compara latência e custo dos modelos em paralelo. |
| `GET` | `/historico?limite=10` | `X-API-Key` | Lista as últimas chamadas salvas. |

### Corpo das requisições (`POST`)

| Campo | Tipo | Padrão | Regras |
| :--- | :--- | :--- | :--- |
| `prompt` | string | obrigatório | mínimo de 3 caracteres |
| `modelo` | string | `gemini-2.5-flash` | `gemini-2.5-flash`, `gpt-4o-mini` ou `claude-sonnet` |
| `temperatura` | float | `0.7` | entre 0.0 e 2.0 (aceito no contrato, ainda não usado pela simulação) |

O `/benchmark` ignora o campo `modelo` e sempre compara os três.

### Códigos de resposta

| Código | Quando |
| :--- | :--- |
| `200` | Sucesso. |
| `403` / `401` | Cabeçalho `X-API-Key` inválido ou ausente. |
| `422` | Corpo inválido (por exemplo, prompt curto demais). |
| `503` | Todos os modelos da fila falharam (`/chat`). |

---

## Exemplos de uso

Substitua `<SUA_API_KEY>` pelo valor do seu `.env`.

**Chat com fallback**

```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Explique o que é um banco relacional", "modelo": "gpt-4o-mini"}'
```

Exemplo de resposta:

```json
{
  "modelo": "gpt-4o-mini",
  "sucesso": true,
  "resposta": "Resposta do gpt-4o-mini para: 'Explique o que é um banco relacional'",
  "latencia": 1.5,
  "custo": 0.0
}
```

> O valor de `modelo` mostra qual provedor realmente respondeu. Se o escolhido falhar, será outro da fila.

**Benchmark paralelo**

```bash
curl -X POST "http://127.0.0.1:8000/benchmark" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Resuma as vantagens da arquitetura assíncrona"}'
```

**Streaming (SSE)**

```bash
curl -N -X POST "http://127.0.0.1:8000/chat/stream" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <SUA_API_KEY>" \
  -d '{"prompt": "Explique Server-Sent Events", "modelo": "gemini-2.5-flash"}'
```

**Histórico**

```bash
curl "http://127.0.0.1:8000/historico?limite=5" \
  -H "X-API-Key: <SUA_API_KEY>"
```

---

## Como a simulação funciona

Toda a lógica está em `app/services/router_engine.py`:

| Modelo | Latência simulada |
| :--- | :--- |
| `gemini-2.5-flash` | 0,8 s |
| `gpt-4o-mini` | 1,5 s |
| `claude-sonnet` | 2,2 s |

- Cada chamada tem **30% de chance de falhar** com `TimeoutError` ou `ConnectionError`, o que exercita o fallback.
- O custo é calculado multiplicando o **número de caracteres** da entrada e da saída por uma tarifa fictícia de cada modelo.
- O streaming divide um texto fixo em palavras e envia uma a cada 0,2 s.

Como as falhas são aleatórias, rodar o mesmo `/chat` duas vezes pode retornar modelos diferentes.

---

## Segurança

- O `.env` está no `.gitignore` e no `.dockerignore`. **Nunca** faça commit dele.
- Não escreva senhas ou chaves direto no `docker-compose.yml`; use sempre `${VARIAVEL}`.
- Use valores fortes e únicos em `API_KEY` e `POSTGRES_PASSWORD`.
- Se algum segredo for parar no Git, trate-o como comprometido e troque o valor. Apagar o arquivo depois não remove o segredo do histórico.
- Em ambientes compartilhados ou de produção, publique a porta do banco apenas em `127.0.0.1` (`"127.0.0.1:5432:5432"`) ou não a publique.

---

## Próximos passos

- Integrar provedores reais (Gemini, OpenAI, Anthropic) em `chamar_provedor`, com as chaves lidas do `.env`.
- Usar o campo `temperatura` nas chamadas.
- Aplicar timeout real por provedor com `asyncio.wait_for`.
- Trocar o `create_all` por migrações com Alembic.
- Adicionar testes automatizados (`pytest` e `httpx`).
- Comparar a chave com `secrets.compare_digest` para evitar ataques de tempo.
- Paginação completa no histórico (`offset`) e validação do limite máximo.

---

## Autor

**Daniel Borazo de Moura** — [@DanielBMoura](https://github.com/DanielBMoura)