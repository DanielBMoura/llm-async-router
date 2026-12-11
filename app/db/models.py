from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base

class HistoricoChamada(Base):
    __tablename__ = 'historico_chamadas'

    id: Mapped[int] = mapped_column(Integer, primary_key = True, index = True)
    prompt: Mapped[str] = mapped_column(Text, nullable = False)
    modelo: Mapped[str] = mapped_column(String(50), nullable = False)
    sucesso: Mapped[bool] = mapped_column(Boolean, nullable = False)
    resposta: Mapped[str] = mapped_column(Text, nullable = False)
    latencia: Mapped[float] = mapped_column(Float, default = 0.0)
    custo: Mapped[float] = mapped_column(Float, default = 0.0)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        default = lambda: datetime.now(timezone.utc)
    )