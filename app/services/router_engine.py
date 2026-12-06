import asyncio
import random
from app.schemas.llm import LLMResponse, BenchmarkItem
from collections.abc import AsyncGenerator

LATENCIA: dict[str, float] = {
    'gemini-2.5-flash': 0.8,
    'gpt-4o-mini': 1.5,
    'claude-sonnet': 2.2
}

modelos_ia: dict[str, dict[str, float]] = {
    'gemini-2.5-flash': {
        'input': 0.00042,   
        'output': 0.0035
    },
    'gpt-4o-mini': {
        'input': 0.00021,
        'output': 0.00084
    },
    'claude-sonnet': {
        'input': 0.0028,
        'output': 0.0140 
    }
}

def calcular_custo(modelo: str, texto_entrada: str, texto_saida: str) -> float:
    try:
        custo_entrada = len(texto_entrada) * modelos_ia[modelo]['input']
        custo_saida = len(texto_saida) * modelos_ia[modelo]['output']

        return custo_entrada + custo_saida

    except KeyError:
        print('Modelo indisponível!')
        return 0.0

async def chamar_provedor(modelo: str, prompt: str) -> LLMResponse:
    try:
        await asyncio.sleep(LATENCIA[modelo])
        latencia = LATENCIA[modelo]

        if random.randint(1, 10) <= 3:
            erro = random.choice([TimeoutError, ConnectionError])
            if erro is TimeoutError:
                raise TimeoutError('Demorou para responder')
            
            raise ConnectionError('Erro de conexão')
        
        resposta_texto = f"Resposta do {modelo} para: '{prompt}'"
        custo_calculado = calcular_custo(modelo, prompt, resposta_texto)

        return LLMResponse (
            modelo = modelo,
            sucesso = True,
            resposta = resposta_texto,
            latencia = latencia,
            custo=custo_calculado
        )

    except KeyError:
        print('Modelo indisponível!')
        return LLMResponse (
            modelo = modelo,
            sucesso = False,
            resposta = 'Modelo indisponível',
            latencia = 0.0
        )

    except TimeoutError as erro:
        print(erro)
        return LLMResponse (
            modelo = modelo,
            sucesso = False,
            resposta = 'Demorou para responder',
            latencia = latencia
        )

    except ConnectionError as erro:
        print(erro)
        return LLMResponse (
            modelo = modelo,
            sucesso = False,
            resposta = 'Erro de conexão',
            latencia = latencia
        )

async def executar_benchmark(prompt: str) -> list[BenchmarkItem]:
    ranking: list[BenchmarkItem] = []
    
    respostas = await asyncio.gather (
        chamar_provedor('gemini-2.5-flash', prompt),
        chamar_provedor('gpt-4o-mini', prompt),
        chamar_provedor('claude-sonnet', prompt)
    )

    for res in respostas:
        if res.sucesso:
            ranking.append(
                BenchmarkItem(
                    modelo = res.modelo,
                    latencia = res.latencia,
                    valor = res.custo
                )
            )

    return sorted(ranking, key=lambda x: x.latencia)

async def executar_com_fallback(lista_ordenada: list[str], prompt: str) -> LLMResponse:
    for modelo in lista_ordenada:
        resposta = await chamar_provedor(modelo, prompt)

        if resposta.sucesso:
            return resposta
        
        print(f'Falha no {modelo}: {resposta.resposta}')
    
    return LLMResponse (
        modelo = 'nenhum',
        sucesso = False,
        resposta = 'Todos os modelos da lista falharam.',
        latencia = 0.0,
    )

async def gerar_stream_resposta(modelo: str, prompt: str) -> AsyncGenerator[str, None]:
    texto_completo = (
        f"Resposta em tempo real gerada pelo modelo {modelo} "
        f"para o seu prompt: '{prompt}'. "
        "Esse fluxo simula a entrega token por token via Server-Sent Events."
    )

    for palavra in texto_completo.split():
        await asyncio.sleep(0.2)
        yield f'data: {palavra} \n\n'

    yield 'data: [DONE]\n\n'