import asyncio
import time
from router.engine import executar_benchmark, executar_com_fallback


async def main() -> None:
    prompt_teste = (
        "Cliente comprou uma camiseta tamanho M, mas ficou pequena. "
        "Como funciona a política de troca e devolução?"
    )

    print("=" * 60)
    print("MODO 1: BENCHMARK PARALELO (Decisão de Arquitetura)")
    print("=" * 60)

    inicio_bench = time.perf_counter()
    ranking = await executar_benchmark(prompt_teste)
    tempo_bench = time.perf_counter() - inicio_bench

    if not ranking:
        print("Nenhum modelo respondeu com sucesso neste teste.")
    else:
        for posicao, item in enumerate(ranking, start=1):
            print(
                f"{posicao}º Lugar: {item['modelo']:<18} | "
                f"Latência: {item['latencia']}s | "
                f"Custo: R$ {item['valor']:.6f}"
            )

    print(f"\nTempo total do benchmark (paralelo): {tempo_bench:.2f}s\n")

    print("=" * 60)
    print("MODO 2: FALLBACK RESILIENTE (Produção / Alta Disponibilidade)")
    print("=" * 60)

    fila_prioridade = ["gemini-2.5-flash", "gpt-4o-mini", "claude-sonnet"]

    inicio_fallback = time.perf_counter()
    resposta_final = await executar_com_fallback(fila_prioridade, prompt_teste)
    tempo_fallback = time.perf_counter() - inicio_fallback

    print("\nResultado entregue ao cliente:")
    print(f"Provedor utilizado: {resposta_final['modelo']}")
    print(f"Sucesso: {resposta_final['sucesso']}")
    print(f"Saída: {resposta_final['resposta']}")
    print(f"Tempo total da operação: {tempo_fallback:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())