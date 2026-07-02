"""Generic JSON webhook adapter (primary). Implements §7.2.

POST {conversation_id, messages:[{role,content}]} -> expects {content: str}.
Timeout 30s, 2 retries with exponential backoff + jitter. Configurable headers for auth.
Outbound calls are rate-limited to `webhook_rps` per agent (§12).

Ethics (§12): only point this at endpoints the customer owns or has authorized in writing.
"""
from __future__ import annotations

import asyncio
import random

import httpx

from ...config import settings
from .base import AgentReply, Turn

_TIMEOUT = 30.0
_MAX_RETRIES = 2


class WebhookAgent:
    def __init__(self, endpoint_url: str, headers: dict[str, str] | None = None) -> None:
        self.endpoint_url = endpoint_url
        self.headers = headers or {}
        # crude per-agent rate limit: min seconds between calls (§12)
        self._min_interval = 1.0 / settings.webhook_rps if settings.webhook_rps > 0 else 0.0
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def _throttle(self) -> None:
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._min_interval - (now - self._last_call)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = asyncio.get_event_loop().time()

    async def send(self, conversation_id: str, history: list[Turn]) -> AgentReply:
        payload = {
            "conversation_id": conversation_id,
            "messages": [
                {"role": "user" if t.role == "persona" else "assistant", "content": t.content}
                for t in history
            ],
        }
        last_exc: Exception | None = None
        async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
            for attempt in range(_MAX_RETRIES + 1):
                await self._throttle()
                try:
                    resp = await http.post(
                        self.endpoint_url, json=payload, headers=self.headers
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    return AgentReply(content=str(data["content"]))
                except Exception as exc:  # noqa: BLE001 — retry any transport/HTTP error
                    last_exc = exc
                    if attempt < _MAX_RETRIES:
                        backoff = 0.5 * (2**attempt) + random.uniform(0, 0.25)
                        await asyncio.sleep(backoff)
        raise RuntimeError(f"webhook agent failed after retries: {last_exc}")
