import json

import anthropic

from app.config import settings
from app.llm.base import LLMProvider, LLMResponse, Message
from app.llm.errors import (
    BadRequest,
    ProviderUnavailable,
    RateLimited,
    ServerError,
)
from app.llm.json_utils import extract_json


class ClaudeProvider(LLMProvider):
    def __init__(self, name: str, model: str) -> None:
        self.name = name
        self.model = model

    async def generate(
        self, messages: list[Message], json_schema: dict | None = None
    ) -> LLMResponse:
        if not settings.anthropic_api_key:
            raise ProviderUnavailable("Brak klucza ANTHROPIC_API_KEY.")

        system_parts = [m.content for m in messages if m.role == "system"]
        if json_schema:
            system_parts.append(
                "Odpowiedz wylacznie poprawnym JSON-em zgodnym z tym schematem, "
                "bez zadnego dodatkowego tekstu:\n" + json.dumps(json_schema)
            )
        chat_messages = [
            {"role": m.role, "content": m.content} for m in messages if m.role != "system"
        ]

        client = anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key,
            timeout=settings.cloud_timeout,
            max_retries=0,
        )
        request = {
            "model": self.model,
            "max_tokens": settings.claude_max_tokens,
            "messages": chat_messages,
        }
        if system_parts:
            request["system"] = "\n\n".join(system_parts)

        try:
            response = await client.messages.create(**request)
        except anthropic.APITimeoutError as error:
            raise ServerError("Claude nie odpowiedzial w zadanym czasie.") from error
        except anthropic.APIConnectionError as error:
            raise ProviderUnavailable("Nie moge polaczyc sie z Claude.") from error
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as error:
            raise ProviderUnavailable("Claude odrzucil klucz API.") from error
        except anthropic.NotFoundError as error:
            raise ProviderUnavailable(f"Model {self.model} nie istnieje.") from error
        except anthropic.RateLimitError as error:
            raise RateLimited("Limit zapytan w Claude.") from error
        except anthropic.BadRequestError as error:
            if "credit balance" in str(error).lower():
                raise ProviderUnavailable("Brak srodkow na koncie Claude.") from error
            raise BadRequest(f"Claude odrzucil zapytanie: {str(error)[:200]}") from error
        except anthropic.APIStatusError as error:
            if error.status_code == 402:
                raise ProviderUnavailable("Brak srodkow na koncie Claude.") from error
            if error.status_code >= 500 or error.status_code == 529:
                raise ServerError(f"Blad serwera Claude ({error.status_code}).") from error
            raise BadRequest(f"Claude odrzucil zapytanie ({error.status_code}).") from error

        text = "".join(block.text for block in response.content if block.type == "text")
        if json_schema:
            text = extract_json(text)

        return LLMResponse(
            text=text,
            provider=self.name,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )