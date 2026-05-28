import logging

from openai import APIError, APITimeoutError, AsyncOpenAI, RateLimitError

from app.config import settings
from app.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

_FALLBACK_TIMEOUT = "Сервис временно перегружен. Попробуйте, пожалуйста, через минуту."
_FALLBACK_RATELIMIT = "Сейчас много обращений к ассистенту. Попробуйте через минуту."
_FALLBACK_API = "Не удалось получить ответ от ассистента. Попробуйте ещё раз чуть позже."
_FALLBACK_EMPTY = "Не удалось сформулировать ответ. Попробуйте переформулировать вопрос."


class LLMClient:
    def __init__(self) -> None:
        kwargs: dict = {
            "api_key": settings.openai_api_key,
            "timeout": settings.request_timeout_seconds,
        }
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self._client = AsyncOpenAI(**kwargs)

    async def reply(self, history: list[dict[str, str]], user_message: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": user_message},
        ]

        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )
        except APITimeoutError:
            logger.warning("LLM timeout")
            return _FALLBACK_TIMEOUT
        except RateLimitError:
            logger.warning("LLM rate-limited")
            return _FALLBACK_RATELIMIT
        except APIError:
            logger.exception("LLM API error")
            return _FALLBACK_API

        content = (response.choices[0].message.content or "").strip()
        return content or _FALLBACK_EMPTY
