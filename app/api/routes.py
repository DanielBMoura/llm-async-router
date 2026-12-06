from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import verificar_api_key
from app.schemas.llm import BenchmarkItem, LLMRequest, LLMResponse
from app.services.router_engine import (
    executar_benchmark, 
    executar_com_fallback,
    gerar_stream_resposta
)
from fastapi.responses import StreamingResponse

router = APIRouter()

@router.get('/health')
def health() -> dict[str, str]:
    return { "status": "ok" }

@router.post('/chat', response_model = LLMResponse, dependencies = [Depends(verificar_api_key)])
async def chat(request: LLMRequest) -> LLMResponse:
    fila_prioridade = list(
        dict.fromkeys([request.modelo, "gemini-2.5-flash", "gpt-4o-mini", "claude-sonnet"])
    )

    resultado = await executar_com_fallback(fila_prioridade, request.prompt)

    if not resultado.sucesso:
        raise HTTPException(status_code = 503, detail = resultado.resposta)
    
    return resultado

@router.post('/benchmark', response_model = list[BenchmarkItem], dependencies = [Depends(verificar_api_key)])
async def benchmark(request: LLMRequest) -> list[BenchmarkItem]:
    return await executar_benchmark(request.prompt)

@router.post('/chat/stream', dependencies = [Depends(verificar_api_key)])
async def chat_stream(request: LLMRequest) -> StreamingResponse:
    return StreamingResponse(
        gerar_stream_resposta(request.modelo, request.prompt),
        media_type = 'text/event-stream'
    )