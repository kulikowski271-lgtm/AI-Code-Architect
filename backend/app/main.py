from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.api.usage import router as usage_router
from app.config import settings
from app.api.sessions import router as sessions_router

app = FastAPI(title="AI Code Architect")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(usage_router)
app.include_router(sessions_router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ollama_url": settings.ollama_base_url,
        "ollama_model": settings.ollama_model,
        "anthropic_key_set": bool(settings.anthropic_api_key),
        "openrouter_key_set": bool(settings.openrouter_api_key),
    }