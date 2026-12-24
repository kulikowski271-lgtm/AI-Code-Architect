import json

import httpx

from app.config import settings
from app.llm.base import LLMProvider, LLMResponse, Message
from app.llm.errors import (
    BadRequest,
    InvalidOutput,
    ProviderUnavailable,
    RateLimited,
    ServerError,
)


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model

    async def generate(
        self, messages: list[Message], json_schema: dict | None = None
    ) -> LLMResponse:
        payload = {
            "model": self.model,
            "messages": [m.model_dump() for m in messages],
            "stream": False,
            "options": {"num_ctx": settings.ollama_num_ctx, "temperature": 0.2},
        }
        if json_schema:
            payload["format"] = json_schema

        try:
            async with httpx.AsyncClient(timeout=settings.ollama_timeout) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.ConnectError as error:
            raise ProviderUnavailable("Nie moge polaczyc sie z Ollama. Czy jest uruchomiona?") from error
        except httpx.TimeoutException as error:
            raise ServerError("Ollama nie odpowiedziala w zadanym czasie.") from error

        self._raise_for_status(response)

        data = response.json()
        text = data["message"]["content"]

        if json_schema:
            try:
                json.loads(text)
            except json.JSONDecodeError as error:
                raise InvalidOutput("Model zwrocil niepoprawny JSON.") from error

        return LLMResponse(
            text=text,
            provider=self.name,
            model=data.get("model", self.model),
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
        )

    def _raise_for_status(self, response: httpx.Response) -> None:
        status = response.status_code
        if status == 200:
            return
        if status == 404:
            raise ProviderUnavailable(
                f"Model {self.model} nie jest pobrany. Uzyj: ollama pull {self.model}"
            )
        if status == 429:
            raise RateLimited("Ollama zglasza przeciazenie.")
        if status >= 500:
            raise ServerError(f"Blad serwera Ollama ({status}).")
        raise BadRequest(f"Ollama odrzucila zapytanie ({status}): {response.text[:200]}")