import asyncio
from collections.abc import Callable

from pydantic import BaseModel

from app.llm.base import LLMProvider, LLMResponse, Message
from app.llm.errors import (
    InvalidOutput,
    LLMError,
    ProviderUnavailable,
    RateLimited,
    ServerError,
)
from app.llm.usage_tracker import UsageTracker

PAID_PROVIDERS = frozenset({"claude-sonnet", "claude-haiku"})
LOCAL_PROVIDERS = frozenset({"ollama"})

JSON_REMINDER = (
    "Twoja poprzednia odpowiedz nie byla poprawnym JSON-em zgodnym ze schematem. "
    "Odpowiedz ponownie wylacznie poprawnym JSON-em."
)


class Attempt(BaseModel):
    provider: str
    outcome: str
    detail: str = ""


class RoutedResponse(LLMResponse):
    cost_usd: float = 0.0
    attempts: list[Attempt] = []


class AllProvidersFailed(LLMError):
    def __init__(self, attempts: list[Attempt]) -> None:
        self.attempts = attempts
        summary = "; ".join(f"{a.provider}: {a.detail or a.outcome}" for a in attempts)
        super().__init__(f"Zaden model nie odpowiedzial. {summary}")


class FallbackRouter:
    def __init__(
        self,
        get_provider: Callable[[str], LLMProvider],
        tracker: UsageTracker,
        cascades: dict[str, list[str]],
        prices: dict[str, tuple[float, float]],
        offline: bool = False,
        monthly_budget_usd: float = 3.0,
        retry_delay: float = 2.0,
    ) -> None:
        self.get_provider = get_provider
        self.tracker = tracker
        self.cascades = cascades
        self.prices = prices
        self.offline = offline
        self.monthly_budget_usd = monthly_budget_usd
        self.retry_delay = retry_delay

    def estimate_cost(self, provider: str, input_tokens: int, output_tokens: int) -> float:
        price_in, price_out = self.prices.get(provider, (0.0, 0.0))
        return (input_tokens * price_in + output_tokens * price_out) / 1_000_000

    def _finish(
        self,
        role: str,
        name: str,
        response: LLMResponse,
        attempts: list[Attempt],
    ) -> RoutedResponse:
        cost = self.estimate_cost(name, response.input_tokens, response.output_tokens)
        self.tracker.record(
            role, name, response.model, response.input_tokens, response.output_tokens, cost
        )
        attempts.append(Attempt(provider=name, outcome="ok"))
        return RoutedResponse(**response.model_dump(), cost_usd=cost, attempts=attempts)

    async def generate_single(
        self,
        name: str,
        messages: list[Message],
        json_schema: dict | None = None,
    ) -> RoutedResponse:
        provider = self.get_provider(name)
        response = await provider.generate(messages, json_schema)
        return self._finish("manual", name, response, [])

    async def generate(
        self,
        role: str,
        messages: list[Message],
        json_schema: dict | None = None,
    ) -> RoutedResponse:
        names = list(self.cascades[role])
        if self.offline:
            names = [n for n in names if n in LOCAL_PROVIDERS]

        attempts: list[Attempt] = []
        for name in names:
            if name in PAID_PROVIDERS and self.tracker.month_spend() >= self.monthly_budget_usd:
                attempts.append(
                    Attempt(
                        provider=name,
                        outcome="pominiety",
                        detail="Przekroczony miesieczny limit wydatkow.",
                    )
                )
                continue

            response = await self._run_provider(
                name, self.get_provider(name), messages, json_schema, attempts
            )
            if response is not None:
                return self._finish(role, name, response, attempts)

        if not attempts:
            attempts.append(
                Attempt(provider="-", outcome="brak", detail="Kaskada jest pusta (tryb offline?).")
            )
        raise AllProvidersFailed(attempts)

    async def _run_provider(
        self,
        name: str,
        provider: LLMProvider,
        messages: list[Message],
        json_schema: dict | None,
        attempts: list[Attempt],
    ) -> LLMResponse | None:
        retried = False
        repaired = False
        current = messages
        while True:
            try:
                return await provider.generate(current, json_schema)
            except ProviderUnavailable as error:
                attempts.append(Attempt(provider=name, outcome="niedostepny", detail=str(error)))
                return None
            except (RateLimited, ServerError) as error:
                if retried:
                    attempts.append(Attempt(provider=name, outcome="blad", detail=str(error)))
                    return None
                retried = True
                attempts.append(Attempt(provider=name, outcome="ponowienie", detail=str(error)))
                await asyncio.sleep(self.retry_delay)
            except InvalidOutput as error:
                if repaired:
                    attempts.append(Attempt(provider=name, outcome="blad", detail=str(error)))
                    return None
                repaired = True
                attempts.append(Attempt(provider=name, outcome="naprawa JSON", detail=str(error)))
                current = messages + [Message(role="user", content=JSON_REMINDER)]