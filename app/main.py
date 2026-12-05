from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(title = "LLM Async Router API")

app.include_router(router)