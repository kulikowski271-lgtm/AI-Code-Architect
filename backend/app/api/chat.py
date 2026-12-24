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
from app.llm.ollama_provider import OllamaProvider

router = APIRouter(prefix="/api")
provider = OllamaProvider()


class ChatRequest(BaseModel):
    messages: list[Message]


@router.post("/chat", response_model=LLMResponse)
async def chat(request: ChatRequest):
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