from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

app = FastAPI(title="AI Code Architect")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ollama_url": settings.ollama_base_url,
        "anthropic_key_set": bool(settings.anthropic_api_key),
        "gemini_key_set": bool(settings.gemini_api_key),
    }
