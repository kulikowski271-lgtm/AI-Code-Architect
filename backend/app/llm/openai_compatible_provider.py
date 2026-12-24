import httpx

from app.llm.base import LLMProvider, LLMResponse, Message
from app.llm.errors import (
    BadRequest,
    InvalidOutput,
    ProviderUnavailable,
    RateLimited,
    ServerError,
)
from app.llm.json_utils import extract_json


class OpenAICompatibleProvider(LLMProvider):
    def __init__(
        self, name: str, base_url: str, api_key: str, model: str, timeout: float
    ) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def generate(
        self, messages: list[Message], json_schema: dict | None = None
    ) -> LLMResponse:
        if not self.api_key:
            raise ProviderUnavailable(f"Brak klucza API dla {self.name}.")
        if not self.model:
            raise ProviderUnavailable(f"Nie ustawiono modelu dla {self.name}.")

        payload = {
            "model": self.model,
            "messages": [m.model_dump() for m in messages],
            "temperature": 0.2,
        }
        if json_schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "response", "schema": json_schema, "strict": True},
            }

        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions", json=payload, headers=headers
                )
        except httpx.ConnectError as error:
            raise ProviderUnavailable(f"Nie moge polaczyc sie z {self.name}.") from error
        except httpx.TimeoutException as error:
            raise ServerError(f"{self.name} nie odpowiedzial w zadanym czasie.") from error

        self._raise_for_status(response)

        data = response.json()
        if "choices" not in data:
            raise ServerError(f"{self.name} zwrocil blad: {str(data.get('error'))[:200]}")

        text = data["choices"][0]["message"].get("content") or ""
        if not text.strip():
            raise InvalidOutput("Model zwrocil pusta odpowiedz.")
        if json_schema:
            text = extract_json(text)

        usage = data.get("usage") or {}
        return LLMResponse(
            text=text,
            provider=self.name,
            model=data.get("model", self.model),
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
        )

    def _raise_for_status(self, response: httpx.Response) -> None:
        status = response.status_code
        if status == 200:
            return
        if status in (401, 403):
            raise ProviderUnavailable(f"{self.name} odrzucil klucz API ({status}).")
        if status == 402:
            raise ProviderUnavailable(f"Brak srodkow na koncie {self.name}.")
        if status == 404:
            raise ProviderUnavailable(f"Model {self.model} nie istnieje w {self.name}.")
        if status == 429:
            raise RateLimited(f"Limit zapytan w {self.name}.")
        if status >= 500:
            raise ServerError(f"Blad serwera {self.name} ({status}).")
        raise BadRequest(f"{self.name} odrzucil zapytanie ({status}): {response.text[:200]}")