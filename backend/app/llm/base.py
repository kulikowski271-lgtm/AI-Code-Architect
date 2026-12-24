from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMResponse(BaseModel):
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def generate(
        self, messages: list[Message], json_schema: dict | None = None
    ) -> LLMResponse:
        """Wysyla wiadomosci do modelu. Z json_schema odpowiedz musi byc poprawnym JSON-em."""