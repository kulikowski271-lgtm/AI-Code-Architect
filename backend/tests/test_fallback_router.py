import pytest

from app.llm.base import LLMProvider, LLMResponse, Message
from app.llm.errors import (
    BadRequest,
    InvalidOutput,
    ProviderUnavailable,
    RateLimited,
    ServerError,
)
from app.llm.fallback_router import AllProvidersFailed, FallbackRouter
from app.llm.usage_tracker import UsageTracker

MESSAGES = [Message(role="user", content="Czesc")]


def ok(name: str, input_tokens: int = 100, output_tokens: int = 50) -> LLMResponse:
    return LLMResponse(
        text="odpowiedz",
        provider=name,
        model=f"{name}-model",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


class FakeProvider(LLMProvider):
    def __init__(self, name: str, *script):
        self.name = name
        self.script = list(script)
        self.calls: list[list[Message]] = []

    async def generate(self, messages, json_schema=None):
        self.calls.append(messages)
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def make_router(providers: dict, cascade=None, **kwargs) -> FallbackRouter:
    return FallbackRouter(
        get_provider=providers.__getitem__,
        tracker=kwargs.pop("tracker", UsageTracker(":memory:")),
        cascades={"architect": cascade or list(providers), "coder": list(providers)},
        prices={"claude-sonnet": (2.0, 10.0), "claude-haiku": (0.10, 0.50)},
        retry_delay=0,
        **kwargs,
    )


async def test_pierwszy_model_odpowiada():
    a = FakeProvider("claude-sonnet", ok("claude-sonnet"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert result.provider == "claude-sonnet"
    assert len(b.calls) == 0
    assert [x.outcome for x in result.attempts] == ["ok"]


async def test_niedostepny_model_przechodzi_do_nastepnego():
    a = FakeProvider("claude-sonnet", ProviderUnavailable("brak klucza"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert result.provider == "ollama"
    assert len(a.calls) == 1
    assert [x.outcome for x in result.attempts] == ["niedostepny", "ok"]


async def test_limit_zapytan_jedno_ponowienie_i_sukces():
    a = FakeProvider("claude-sonnet", RateLimited("limit"), ok("claude-sonnet"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert result.provider == "claude-sonnet"
    assert len(a.calls) == 2
    assert len(b.calls) == 0


async def test_dwa_bledy_serwera_przechodza_do_nastepnego():
    a = FakeProvider("claude-sonnet", ServerError("500"), ServerError("500"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert result.provider == "ollama"
    assert len(a.calls) == 2


async def test_zly_json_jedna_naprawa_na_tym_samym_modelu():
    a = FakeProvider("claude-sonnet", InvalidOutput("zly json"), ok("claude-sonnet"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate(
        "architect", MESSAGES, json_schema={"type": "object"}
    )
    assert result.provider == "claude-sonnet"
    assert len(a.calls) == 2
    assert len(a.calls[1]) == len(MESSAGES) + 1
    assert "JSON" in a.calls[1][-1].content


async def test_dwa_zle_json_przechodza_do_nastepnego():
    a = FakeProvider("claude-sonnet", InvalidOutput("x"), InvalidOutput("x"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert result.provider == "ollama"


async def test_blad_zapytania_zatrzymuje_kaskade():
    a = FakeProvider("claude-sonnet", BadRequest("zle zapytanie"))
    b = FakeProvider("ollama", ok("ollama"))
    with pytest.raises(BadRequest):
        await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert len(b.calls) == 0


async def test_wszystkie_modele_zawiodly():
    a = FakeProvider("claude-sonnet", ProviderUnavailable("brak klucza"))
    b = FakeProvider("ollama", ProviderUnavailable("serwer wylaczony"))
    with pytest.raises(AllProvidersFailed) as info:
        await make_router({"claude-sonnet": a, "ollama": b}).generate("architect", MESSAGES)
    assert [x.provider for x in info.value.attempts] == ["claude-sonnet", "ollama"]


async def test_przekroczony_limit_pomija_platne_modele():
    tracker = UsageTracker(":memory:")
    tracker.record("architect", "claude-sonnet", "m", 1, 1, 5.0)
    a = FakeProvider("claude-sonnet", ok("claude-sonnet"))
    b = FakeProvider("ollama", ok("ollama"))
    router = make_router(
        {"claude-sonnet": a, "ollama": b}, tracker=tracker, monthly_budget_usd=3.0
    )
    result = await router.generate("architect", MESSAGES)
    assert result.provider == "ollama"
    assert len(a.calls) == 0
    assert result.attempts[0].outcome == "pominiety"


async def test_tryb_offline_uzywa_tylko_ollamy():
    a = FakeProvider("claude-sonnet", ok("claude-sonnet"))
    b = FakeProvider("ollama", ok("ollama"))
    result = await make_router({"claude-sonnet": a, "ollama": b}, offline=True).generate(
        "architect", MESSAGES
    )
    assert result.provider == "ollama"
    assert len(a.calls) == 0


async def test_tryb_offline_bez_ollamy_zwraca_blad():
    a = FakeProvider("claude-sonnet", ok("claude-sonnet"))
    with pytest.raises(AllProvidersFailed):
        await make_router({"claude-sonnet": a}, offline=True).generate("architect", MESSAGES)


async def test_koszt_jest_liczony_i_zapisywany():
    tracker = UsageTracker(":memory:")
    a = FakeProvider("claude-haiku", ok("claude-haiku", 1_000_000, 1_000_000))
    router = make_router({"claude-haiku": a}, tracker=tracker)
    result = await router.generate("coder", MESSAGES)
    assert result.cost_usd == pytest.approx(0.60)
    assert tracker.month_spend() == pytest.approx(0.60)
    assert tracker.summary()["by_provider"][0]["requests"] == 1


async def test_darmowe_modele_nie_kosztuja():
    tracker = UsageTracker(":memory:")
    b = FakeProvider("ollama", ok("ollama", 5000, 5000))
    result = await make_router({"ollama": b}, tracker=tracker).generate("coder", MESSAGES)
    assert result.cost_usd == 0
    assert tracker.month_spend() == 0


async def test_tryb_reczny_omija_kaskade_i_zapisuje_zuzycie():
    tracker = UsageTracker(":memory:")
    b = FakeProvider("ollama", ok("ollama"))
    router = make_router({"ollama": b}, tracker=tracker)
    result = await router.generate_single("ollama", MESSAGES)
    assert result.provider == "ollama"
    assert tracker.summary()["by_provider"][0]["requests"] == 1