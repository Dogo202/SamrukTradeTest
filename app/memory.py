"""Per-user rolling conversation memory.

MVP-реализация — in-memory с asyncio.Lock. Интерфейс намеренно совпадает
с тем, что отдаёт OpenAI Chat Completions ({"role", "content"}), поэтому
позже можно подменить backend на Redis/SQLite, не трогая handlers/llm.
"""

import asyncio
from collections import deque
from dataclasses import dataclass
from time import time
from typing import Literal

Role = Literal["user", "assistant"]


@dataclass
class _Message:
    role: Role
    content: str
    ts: float


class ConversationMemory:
    def __init__(self, max_turns: int = 10, ttl_seconds: int = 60 * 60 * 2) -> None:
        # один "ход" = пара user+assistant, поэтому удваиваем
        self._max_messages = max_turns * 2
        self._ttl = ttl_seconds
        self._store: dict[int, deque[_Message]] = {}
        self._lock = asyncio.Lock()

    async def append(self, user_id: int, role: Role, content: str) -> None:
        async with self._lock:
            dq = self._store.setdefault(user_id, deque(maxlen=self._max_messages))
            dq.append(_Message(role=role, content=content, ts=time()))

    async def history(self, user_id: int) -> list[dict[str, str]]:
        async with self._lock:
            dq = self._store.get(user_id)
            if not dq:
                return []
            now = time()
            while dq and now - dq[0].ts > self._ttl:
                dq.popleft()
            return [{"role": m.role, "content": m.content} for m in dq]

    async def reset(self, user_id: int) -> None:
        async with self._lock:
            self._store.pop(user_id, None)
