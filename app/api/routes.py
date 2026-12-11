from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import verificar_api_key
from app.schemas.llm import BenchmarkItem, LLMRequest, LLMResponse, HistoricoItem
from app.services.router_engine import (
    executar_benchmark, 
    executar_com_fallback,
    gerar_stream_resposta
)
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.db.models import HistoricoChamada 

router = APIRouter()

@router.get('/health')
def health() -> dict[str, str]:
    return { "status": "ok" }

@router.post('/chat', response_model = LLMResponse, dependencies = [Depends(verificar_api_key)])
async def chat(
    request: LLMRequest,
    db: AsyncSession = Depends(get_db)
) -> LLMResponse:
    fila_prioridade = list(
        dict.fromkeys([request.modelo, "gemini-2.5-flash", "gpt-4o-mini", "claude-sonnet"])
    )

    resultado = await executar_com_fallback(fila_prioridade, request.prompt)
    
    novo_registro = HistoricoChamada(
        prompt=request.prompt,
        modelo=resultado.modelo,
        sucesso=resultado.sucesso,
        resposta=resultado.resposta,
        latencia=resultado.latencia,
        custo=resultado.custo
    )
    db.add(novo_registro)
    await db.commit()

    if not resultado.sucesso:
        raise HTTPException(status_code = 503, detail = resultado.resposta)
    
    return resultado

@router.get('/historico', response_model = list[HistoricoItem], dependencies = [Depends(verificar_api_key)])
async def listar_historico(
    limite: int = 10,
    db: AsyncSession = Depends(get_db)
) -> list[HistoricoChamada]:
    consulta = (
        select(HistoricoChamada)
        .order_by(HistoricoChamada.id.desc())
        .limit(limite)
    )
    resultado = await db.execute(consulta)
    
    return list(resultado.scalars().all())


@router.post('/benchmark', response_model = list[BenchmarkItem], dependencies = [Depends(verificar_api_key)])
async def benchmark(request: LLMRequest) -> list[BenchmarkItem]:
    return await executar_benchmark(request.prompt)

@router.post('/chat/stream', dependencies = [Depends(verificar_api_key)])
async def chat_stream(request: LLMRequest) -> StreamingResponse:
    return StreamingResponse(
        gerar_stream_resposta(request.modelo, request.prompt),
        media_type = 'text/event-stream'
    )