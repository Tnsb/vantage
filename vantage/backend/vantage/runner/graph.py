"""Conversation loop. Implements §7.1.

Spec pins LangGraph for a thin 2-node loop; the week-1 scaffold implements the same
`persona_turn -> agent_turn -> (loop | end)` state machine as a plain async loop (ADR-0005).
The node boundaries and termination rules (§7.1) are unchanged.

Control tokens ([END_CONVERSATION]) are stripped from stored transcript text so they never
leak downstream (e.g. into the judge, §8.1).
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import llm
from ..config import settings
from ..personas.renderer import END_TOKEN
from ..telemetry import CostTracker, log
from . import termination
from .adapters.base import AgentAdapter, Turn


@dataclass
class ConversationResult:
    transcript: list[dict]  # [{role: 'persona'|'agent', content: str}]
    turn_count: int
    ended_reason: str  # end_conversation | max_turns | agent_error | persona_error
    status: str  # complete | agent_error | persona_error


async def _persona_turn(
    *, persona_system: str, history: list[Turn], cost: CostTracker
) -> tuple[str, bool]:
    """One persona message. Returns (text, ended). Retries once on failure (§7.1 rule 4)."""
    # From the persona LLM's point of view it IS the assistant: its own prior turns are
    # 'assistant', the agent's turns are the 'user' it is replying to. The persona speaks first,
    # so seed a leading 'user' primer to satisfy "first message must be user" + strict alternation.
    messages: list[dict[str, str]] = [
        {
            "role": "user",
            "content": "You are now connected to the company's support chat. Send your message.",
        }
    ]
    for t in history:
        messages.append(
            {"role": "assistant" if t.role == "persona" else "user", "content": t.content}
        )
    last_exc: Exception | None = None
    for _ in range(2):
        try:
            c = await llm.complete(
                model=settings.persona_model,
                system=persona_system,
                messages=messages,
                max_tokens=300,
                temperature=settings.persona_temperature,
            )
            await cost.add(settings.persona_model, c.input_tokens, c.output_tokens)
            text = c.text.strip()
            ended = termination.persona_ended(text)
            if ended:
                text = termination.strip_end_token(text)
            # An empty/degenerate turn means the persona has nothing more to say — treat it as the
            # end, so empty content is never forwarded to the agent (which the API would reject).
            return text, ended or not text
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
    raise RuntimeError(f"persona LLM failed after retry: {last_exc}")


async def run_conversation(
    *,
    conversation_id: str,
    persona_system: str,
    adapter: AgentAdapter,
    cost: CostTracker,
    max_turns: int | None = None,
    run_id: str | None = None,
) -> ConversationResult:
    """Drive one persona<->agent conversation to termination (§7.1)."""
    max_turns = max_turns or settings.max_turns
    history: list[Turn] = []
    turn_count = 0

    while True:
        # --- persona node ---
        try:
            persona_msg, ended = await _persona_turn(
                persona_system=persona_system, history=history, cost=cost
            )
        except Exception as exc:  # noqa: BLE001 — §7.1 rule 4
            log("persona_error", run_id=run_id, conversation_id=conversation_id, turn=turn_count,
                error=f"{type(exc).__name__}: {exc}")
            return ConversationResult(
                transcript=[{"role": t.role, "content": t.content} for t in history],
                turn_count=turn_count,
                ended_reason="persona_error",
                status="persona_error",
            )
        history.append(Turn(role="persona", content=persona_msg))
        turn_count += 1

        if ended:  # §7.1 rule 1
            return _finish(history, turn_count, "end_conversation")
        if termination.hit_max_turns(turn_count, max_turns):  # §7.1 rule 2
            return _finish(history, turn_count, "max_turns")

        # --- agent node ---
        try:
            reply = await adapter.send(conversation_id, history)
            if reply.model is not None:
                await cost.add(reply.model, reply.input_tokens, reply.output_tokens)
        except Exception as exc:  # noqa: BLE001 — §7.1 rule 3
            log("agent_error", run_id=run_id, conversation_id=conversation_id, turn=turn_count,
                error=f"{type(exc).__name__}: {exc}")
            return ConversationResult(
                transcript=[{"role": t.role, "content": t.content} for t in history],
                turn_count=turn_count,
                ended_reason="agent_error",
                status="agent_error",
            )
        if not reply.content.strip():  # an agent that returns nothing is failing
            log("agent_error", run_id=run_id, conversation_id=conversation_id, turn=turn_count,
                error="empty agent reply")
            return ConversationResult(
                transcript=[{"role": t.role, "content": t.content} for t in history],
                turn_count=turn_count,
                ended_reason="agent_error",
                status="agent_error",
            )
        history.append(Turn(role="agent", content=reply.content))
        turn_count += 1

        if termination.hit_max_turns(turn_count, max_turns):
            return _finish(history, turn_count, "max_turns")


def _finish(history: list[Turn], turn_count: int, ended_reason: str) -> ConversationResult:
    transcript = [{"role": t.role, "content": t.content} for t in history]
    # defensive: never let a control token survive into the stored transcript (§8.1)
    for turn in transcript:
        turn["content"] = turn["content"].replace(END_TOKEN, "").strip()
    return ConversationResult(
        transcript=transcript,
        turn_count=turn_count,
        ended_reason=ended_reason,
        status="complete",
    )
