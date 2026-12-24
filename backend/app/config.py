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

    architect_cascade: str = "claude-sonnet,claude-haiku,openrouter,ollama"
    coder_cascade: str = "claude-haiku,openrouter,ollama"
    offline_mode: bool = False
    monthly_budget_usd: float = 3.0
    retry_delay_seconds: float = 2.0
    usage_db_path: str = "data/usage.db"

    price_claude_sonnet_input: float = 2.0
    price_claude_sonnet_output: float = 10.0
    price_claude_haiku_input: float = 0.10
    price_claude_haiku_output: float = 0.50


settings = Settings()