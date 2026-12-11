from fastapi import FastAPI
from app.api.routes import router
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from app.db.database import Base, engine
import app.db.models

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
    title = 'LLM Async Router API',
    version = '0.2.0',
    lifespan = lifespan
)

app.include_router(router)