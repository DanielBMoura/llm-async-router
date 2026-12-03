# LLM Async Router & Benchmark

Roteador assíncrono em Python para orquestração de múltiplos provedores de LLMs, focado em **resiliência (fallback)** e **otimização de custo/latência (benchmark)**.

## Funcionalidades
- **Benchmark Paralelo (`asyncio.gather`):** Dispara prompts simultaneamente para múltiplos modelos, calcula o custo estimado por caracteres e gera um ranking ordenado por latência.
- **Fallback Resiliente:** Executa chamadas seguindo uma fila de prioridade e aciona automaticamente o próximo provedor em caso de falha (`TimeoutError` ou `ConnectionError`).

## Como executar
Este projeto utiliza o [uv](https://docs.astral.sh/uv/) para gerenciamento de dependências e ambientes virtuais.

```bash
uv run main.py