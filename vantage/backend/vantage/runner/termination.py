"""End-of-conversation detection rules. Implements §7.1.

First match wins:
  1. Persona emits [END_CONVERSATION].
  2. turn_count >= max_turns -> ended_reason = "max_turns".
  3. Agent adapter error after retries -> "agent_error" (kept, flagged, excluded from rate
     metrics, counted in error_rate).
  4. Persona LLM refusal/failure -> retry once with same seed context; then "persona_error".
Rules (3)/(4) are signalled by the caller; this module owns (1) and (2).
"""
from __future__ import annotations

from ..personas.renderer import END_TOKEN


def persona_ended(message: str) -> bool:
    """True if the persona signalled end-of-conversation (§7.1 rule 1)."""
    return END_TOKEN in message


def strip_end_token(message: str) -> str:
    """Remove the control token from a persona message before it is stored/shown."""
    return message.replace(END_TOKEN, "").strip()


def hit_max_turns(turn_count: int, max_turns: int) -> bool:
    """§7.1 rule 2."""
    return turn_count >= max_turns
