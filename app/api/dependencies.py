from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from app.config import settings

api_key_header = APIKeyHeader(name = "X-API-Key", auto_error = True)

def verificar_api_key(chave_enviada: str = Security(api_key_header)) -> str:
    if chave_enviada != settings.api_key:
        raise HTTPException(status_code=403, detail="API Key inválida.")
    return chave_enviada