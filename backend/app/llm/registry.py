from app.config import settings
from app.llm.base import LLMProvider
from app.llm.claude_provider import ClaudeProvider
from app.llm.ollama_provider import OllamaProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider


def available_providers() -> list[str]:
    return ["ollama", "openrouter", "claude-sonnet", "claude-haiku"]


def get_provider(name: str) -> LLMProvider:
    if name == "ollama":
        return OllamaProvider()
    if name == "openrouter":
        return OpenAICompatibleProvider(
            name="openrouter",
            base_url=settings.openrouter_base_url,
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            timeout=settings.cloud_timeout,
        )
    if name == "claude-sonnet":
        return ClaudeProvider(name, settings.claude_sonnet_model)
    if name == "claude-haiku":
        return ClaudeProvider(name, settings.claude_haiku_model)
    raise KeyError(name)