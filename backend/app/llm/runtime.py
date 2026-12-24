from app.config import settings
from app.llm.fallback_router import FallbackRouter
from app.llm.registry import get_provider
from app.llm.usage_tracker import UsageTracker


def parse_cascade(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


tracker = UsageTracker(settings.usage_db_path)

router = FallbackRouter(
    get_provider=get_provider,
    tracker=tracker,
    cascades={
        "architect": parse_cascade(settings.architect_cascade),
        "coder": parse_cascade(settings.coder_cascade),
    },
    prices={
        "claude-sonnet": (settings.price_claude_sonnet_input, settings.price_claude_sonnet_output),
        "claude-haiku": (settings.price_claude_haiku_input, settings.price_claude_haiku_output),
    },
    offline=settings.offline_mode,
    monthly_budget_usd=settings.monthly_budget_usd,
    retry_delay=settings.retry_delay_seconds,
)