"""Anthropic client wrapper. Internal helper used by personas (§6) and the mock agent (§7.2).

Thin async wrapper over the Anthropic SDK that returns text plus usage so the CostTracker
(telemetry.py) can enforce the per-run cap. Model strings come from config, never hardcoded.
Haiku 4.5 accepts `temperature` and does NOT support adaptive thinking/effort, so we send a
plain messages request.
"""
from __future__ import annotations

from dataclasses import dataclass

from anthropic import AsyncAnthropic

from .config import settings

_client: AsyncAnthropic | None = None


def client() -> AsyncAnthropic:
    global _client
    if _client is None:
        # Prefer the key from config (backend/.env); if blank, pass None so the SDK falls back
        # to the ANTHROPIC_API_KEY env var or an `ant auth login` profile.
        _client = AsyncAnthropic(api_key=settings.anthropic_api_key or None)
    return _client


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


async def complete(
    *,
    model: str,
    system: str,
    messages: list[dict[str, str]],
    max_tokens: int = 1024,
    temperature: float | None = None,
) -> Completion:
    """Single non-streaming completion. `temperature` is omitted from the request when None
    (required for models that reject non-default sampling params, e.g. Sonnet 5)."""
    kwargs: dict[str, object] = {
        "model": model,
        "system": system,
        "messages": messages,
        "max_tokens": max_tokens,
    }
    if temperature is not None:
        kwargs["temperature"] = temperature

    resp = await client().messages.create(**kwargs)  # type: ignore[arg-type]
    text = "".join(block.text for block in resp.content if block.type == "text")
    return Completion(
        text=text,
        input_tokens=resp.usage.input_tokens,
        output_tokens=resp.usage.output_tokens,
    )
