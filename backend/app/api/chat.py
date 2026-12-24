from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.llm.base import Message
from app.llm.errors import (
    BadRequest,
    InvalidOutput,
    LLMError,
    ProviderUnavailable,
    RateLimited,
)
from app.llm.fallback_router import AllProvidersFailed, RoutedResponse
from app.llm.registry import available_providers
from app.llm.runtime import router as llm_router

router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    messages: list[Message]
    role: Literal["architect", "coder"] | None = None
    provider: str = "ollama"
    json_schema: dict | None = None


@router.post("/chat", response_model=RoutedResponse)
async def chat(request: ChatRequest):
    try:
        if request.role:
            return await llm_router.generate(request.role, request.messages, request.json_schema)
        return await llm_router.generate_single(
            request.provider, request.messages, request.json_schema
        )
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Nieznany dostawca. Dostepni: {', '.join(available_providers())}",
        )
    except AllProvidersFailed as error:
        raise HTTPException(
            status_code=502,
            detail={
                "message": str(error),
                "attempts": [a.model_dump() for a in error.attempts],
            },
        )
    except ProviderUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error))
    except RateLimited as error:
        raise HTTPException(status_code=429, detail=str(error))
    except BadRequest as error:
        raise HTTPException(status_code=400, detail=str(error))
    except (InvalidOutput, LLMError) as error:
        raise HTTPException(status_code=502, detail=str(error))