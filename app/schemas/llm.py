from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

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

class HistoricoItem(BaseModel):
    id: int
    prompt: str
    modelo: str
    sucesso: bool
    resposta: str
    latencia: float
    custo: float
    criado_em: datetime

    model_config = ConfigDict(from_attributes = True)