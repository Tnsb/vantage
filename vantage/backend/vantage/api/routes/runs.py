"""Run launch + status. Week-1 subset of the runs API (§7.3).

POST /runs   -> seed + execute a run against the built-in mock agent, return the outcome.
GET  /runs/{id} -> run status + cost + partial flag.

Runs execute in a background task; poll GET /runs/{id} (or, from wk3, subscribe to the SSE
progress stream) for progress. A partial=true run must be surfaced prominently in the UI (§7.3).
"""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...db import repo
from ...service import execute_run, seed_run

router = APIRouter()


class LaunchRequest(BaseModel):
    persona_set_file: str = "subscription_ecom_cancellation_v1.yaml"
    n: int = 20
    agent_name: str = "mock-retention-agent"
    variant: str = "before"  # 'before' | 'after' (the two mock prompt variants)
    cost_cap_usd: float | None = None


class LaunchResponse(BaseModel):
    run_id: str


@router.post("/runs", response_model=LaunchResponse)
async def launch_run(req: LaunchRequest) -> LaunchResponse:
    run_id, persona_set = await seed_run(
        persona_set_file=req.persona_set_file,
        n=req.n,
        agent_name=req.agent_name,
    )

    async def _bg() -> None:
        await execute_run(
            run_id=run_id,
            persona_set=persona_set,
            adapter_variant=req.variant,
            cost_cap_usd=req.cost_cap_usd,
        )

    asyncio.create_task(_bg())
    return LaunchResponse(run_id=run_id)


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, object]:
    run = await repo.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return {
        "id": run.id,
        "status": run.status,
        "n_conversations": run.n_conversations,
        "cost_usd": float(run.cost_usd),
        "partial": bool((run.config_json or {}).get("partial", False)),
        "baseline_run_id": run.baseline_run_id,
    }
