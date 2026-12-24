from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.llm.base import LLMResponse, Message
from app.llm.errors import (
    BadRequest,
    InvalidOutput,
    LLMError,
    ProviderUnavailable,
    RateLimited,
)
from app.llm.registry import available_providers, get_provider

router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    messages: list[Message]
    provider: str = "ollama"


@router.post("/chat", response_model=LLMResponse)
async def chat(request: ChatRequest):
    try:
        provider = get_provider(request.provider)
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Nieznany dostawca. Dostepni: {', '.join(available_providers())}",
        )

    try:
        return await provider.generate(request.messages)
    except ProviderUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error))
    except RateLimited as error:
        raise HTTPException(status_code=429, detail=str(error))
    except BadRequest as error:
        raise HTTPException(status_code=400, detail=str(error))
    except (InvalidOutput, LLMError) as error:
        raise HTTPException(status_code=502, detail=str(error))