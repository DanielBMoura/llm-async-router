import asyncio
import random
from router import models
from router.models import LLMResponse, BenchmarkItem, calcular_custo

LATENCIA: dict[str, float] = {
    'gemini-2.5-flash': 0.8,
    'gpt-4o-mini': 1.5,
    'claude-sonnet': 2.2
}

async def chamar_provedor(modelo: str, prompt: str) -> LLMResponse:
    try:
        await asyncio.sleep(LATENCIA[modelo])
        latencia = LATENCIA[modelo]

        if random.randint(1, 10) <= 3:
            erro = random.choice([TimeoutError, ConnectionError])
            if erro is TimeoutError:
                raise TimeoutError('Demorou para responder')
            else:
                raise ConnectionError('Erro de conexão')

        return LLMResponse (
            modelo=modelo,
            sucesso=True,
            resposta=f"Resposta do {modelo} para: '{prompt}'",
            latencia=latencia
        )

    except KeyError:
        print('Modelo indisponível!')
        return LLMResponse (
            modelo=modelo,
            sucesso=False,
            resposta='Modelo indisponível',
            latencia=0.0
        )

    except TimeoutError as erro:
        print(erro)
        return LLMResponse (
            modelo=modelo,
            sucesso=False,
            resposta='Demorou para responder',
            latencia=latencia
        )

    except ConnectionError as erro:
        print(erro)
        return LLMResponse (
            modelo=modelo,
            sucesso=False,
            resposta='Erro de conexão',
            latencia=latencia
        )

async def executar_benchmark(prompt: str) -> list[BenchmarkItem]:
    ranking: list[BenchmarkItem] = []
    
    respostas = await asyncio.gather (
        chamar_provedor('gemini-2.5-flash', prompt),
        chamar_provedor('gpt-4o-mini', prompt),
        chamar_provedor('claude-sonnet', prompt)
    )

    for res in respostas:
        if res.sucesso is True:
            modelo = res.modelo
            resposta_texto = res.resposta
            latencia = res.latencia

            custo = models.calcular_custo(modelo, prompt, resposta_texto)

            ranking.append(
                BenchmarkItem(
                    modelo=modelo,
                    latencia=latencia,
                    valor=custo
                )
            )

    return sorted(ranking, key=lambda x: x.latencia)

async def executar_com_fallback(lista_ordenada: list[str], prompt: str) -> LLMResponse:
    for modelo in lista_ordenada:
        resposta = await chamar_provedor(modelo, prompt)

        if resposta.sucesso is True:
            return resposta
        
        print(f'Falha no {modelo}: {resposta.resposta}')
    
    return LLMResponse (
        modelo='nenhum',
        sucesso=False,
        resposta='Todos os modelos da lista falharam.',
        latencia=0.0,
    )