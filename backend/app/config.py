from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_num_ctx: int = 8192
    ollama_timeout: float = 300.0

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = ""

    anthropic_api_key: str = ""
    claude_sonnet_model: str = "claude-sonnet-5-5"
    claude_haiku_model: str = "claude-haiku-5-5"
    claude_max_tokens: int = 4096

    cloud_timeout: float = 120.0


settings = Settings()