"""asyncio fan-out, concurrency, cost cap, resume. Implements §7.3.

- asyncio semaphore, default concurrency 20 (config).
- Cost cap: hard USD ceiling per run; exceeding it cancels pending conversations and marks the
  run complete with partial=true in config_json.
- Resumability: on start, query the DB for this run's incomplete conversations and only launch
  those. Crash-safe by construction; no in-memory-only state.
- Emits SSE events via an optional async callback.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from ..config import settings
from ..db import repo
from ..personas.library import PersonaSet
from ..personas.renderer import render_persona_prompt
from ..personas.schema import PersonaSample
from ..telemetry import CostTracker, log
from .adapters.base import AgentAdapter
from .graph import run_conversation

EventCallback = Callable[[str, dict], Awaitable[None]]


@dataclass
class RunOutcome:
    completed: int
    total: int
    cost_usd: float
    partial: bool


async def _noop(event: str, data: dict) -> None:  # default SSE sink
    return None


async def run(
    *,
    run_id: str,
    persona_set: PersonaSet,
    adapter: AgentAdapter,
    cost_cap_usd: float | None = None,
    max_concurrency: int | None = None,
    on_event: EventCallback | None = None,
) -> RunOutcome:
    """Execute (or resume) a run: fan out incomplete conversations against the target agent."""
    on_event = on_event or _noop
    cost = CostTracker(cost_cap_usd or settings.run_cost_cap_usd)
    sem = asyncio.Semaphore(max_concurrency or settings.max_concurrency)

    pending = await repo.incomplete_conversations(run_id)  # crash-safe resume (§7.3)
    total = pending  # length used below
    n_total = len(pending)
    await repo.set_run_status(run_id, "running")
    await on_event("run_started", {"run_id": run_id, "total": n_total})
    log("run_started", run_id=run_id, total=n_total)

    completed = 0
    stop = asyncio.Event()  # set when the cost cap trips

    async def _one(conv_id: str, persona_id: str) -> None:
        nonlocal completed
        if stop.is_set():
            return
        async with sem:
            if stop.is_set() or cost.over_cap:
                stop.set()
                return
            await repo.mark_conversation_running(conv_id)
            persona_row = await repo.get_persona(persona_id)
            if persona_row is None:
                return
            sample = PersonaSample(**persona_row.sample_json)
            system = render_persona_prompt(sample, persona_set)
            result = await run_conversation(
                conversation_id=conv_id,
                persona_system=system,
                adapter=adapter,
                cost=cost,
                run_id=run_id,
            )
            await repo.complete_conversation(
                conv_id,
                transcript=result.transcript,
                turn_count=result.turn_count,
                ended_reason=result.ended_reason,
                status=result.status,
            )
            completed += 1
            await on_event(
                "conversation_complete",
                {"run_id": run_id, "n": completed, "total": n_total},
            )
            log(
                "conversation_complete",
                run_id=run_id,
                conversation_id=conv_id,
                ended_reason=result.ended_reason,
                status=result.status,
                cost_usd=round(cost.usd, 4),
            )
            if cost.over_cap:
                stop.set()

    await asyncio.gather(*(_one(c.id, c.persona_id) for c in total))

    partial = cost.over_cap and completed < n_total
    await repo.finalize_run(
        run_id, status="complete", cost_usd=round(cost.usd, 4), partial=partial
    )
    if partial:
        await on_event("run_partial", {"run_id": run_id, "completed": completed, "total": n_total})
        log("run_partial", run_id=run_id, completed=completed, total=n_total, cost_usd=cost.usd)
    await on_event("report_ready", {"run_id": run_id})
    log("run_complete", run_id=run_id, completed=completed, cost_usd=round(cost.usd, 4))
    return RunOutcome(
        completed=completed, total=n_total, cost_usd=round(cost.usd, 4), partial=partial
    )
