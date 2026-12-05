import asyncio
from pydantic import BaseModel, Field

class LLMRequest(BaseModel):
    prompt: str = Field(..., min_length=3, description='Prompt enviado ao modelo')
    modelo: str = Field(default='gemini-2.5-flash', description='Nome do modelo alvo')
    temperatura: float = Field(default=0.7, ge=0.0, le=2.0)

class LLMResponse(BaseModel):
    modelo: str
    sucesso: bool
    resposta: str
    latencia: float = Field(default=0.0, ge=0.0)
    custo: float = Field(default=0.0, ge=0.0)

class BenchmarkItem(BaseModel):
    modelo: str
    latencia: float
    valor: float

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

if __name__ == '__main__':
    total = calcular_custo('gemini-2.5-flash', 'Quanto é 2+3', 'O resultado da operação é 5')
    print(f'Custo total: R$ {total}')