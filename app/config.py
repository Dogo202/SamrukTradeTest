import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is required")
    return value


@dataclass(frozen=True)
class Settings:
    bot_token: str
    openai_api_key: str
    openai_model: str
    openai_base_url: str | None
    history_max_turns: int
    request_timeout_seconds: float
    max_tokens: int
    temperature: float
    log_level: str


def load_settings() -> Settings:
    return Settings(
        bot_token=_required("BOT_TOKEN"),
        openai_api_key=_required("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        openai_base_url=os.getenv("OPENAI_BASE_URL") or None,
        history_max_turns=int(os.getenv("HISTORY_MAX_TURNS", "10")),
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT", "30")),
        max_tokens=int(os.getenv("MAX_TOKENS", "600")),
        temperature=float(os.getenv("TEMPERATURE", "0.2")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


settings = load_settings()
