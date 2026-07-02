"""Demo CLI. Backs scripts/demo.sh (§13, week-1 deliverable).

    python -m vantage.cli --n 20

Seeds a run against the built-in mock agent, executes it end-to-end, and prints a one-line
summary (conversations completed, ended-reason breakdown, cost). This exercises the whole
week-1 path: persona engine -> runner -> mock agent -> transcripts in DB, resumable.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter

from sqlalchemy import select

from .db.models import Conversation
from .db.session import Session, init_db
from .service import execute_run, seed_run


async def _summary(run_id: str) -> None:
    async with Session() as s:
        rows = (
            await s.execute(select(Conversation).where(Conversation.run_id == run_id))
        ).scalars().all()
    reasons = Counter(c.ended_reason or "unfinished" for c in rows)
    statuses = Counter(c.status for c in rows)
    print(f"  conversations: {len(rows)}")
    print(f"  status:  {dict(statuses)}")
    print(f"  ended:   {dict(reasons)}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Vantage demo runner (week 1)")
    parser.add_argument("--n", type=int, default=20, help="number of conversations")
    parser.add_argument(
        "--persona-set",
        default="subscription_ecom_cancellation_v1.yaml",
        help="persona set file under personas/library/",
    )
    parser.add_argument(
        "--variant", default="before", choices=["before", "after"], help="mock agent variant"
    )
    parser.add_argument(
        "--cost-cap-usd",
        type=float,
        default=None,
        help="override the per-run cost cap (demo runs set this higher than the $5 default)",
    )
    args = parser.parse_args()

    await init_db()
    print(f"Seeding run: n={args.n} variant={args.variant}")
    run_id, persona_set = await seed_run(
        persona_set_file=args.persona_set, n=args.n, agent_name="mock-retention-agent"
    )
    print(f"Run {run_id} seeded. Executing against mock agent...")
    outcome = await execute_run(
        run_id=run_id,
        persona_set=persona_set,
        adapter_variant=args.variant,
        cost_cap_usd=args.cost_cap_usd,
    )
    print(f"Run {run_id} complete:")
    print(f"  completed: {outcome.completed}/{outcome.total}")
    print(f"  cost_usd:  ${outcome.cost_usd:.4f}")
    print(f"  partial:   {outcome.partial}")
    await _summary(run_id)
    from .telemetry import run_log_path

    print(f"  log:       {run_log_path(run_id)}")
    print(f"  export:    python -m vantage.export {run_id}")


if __name__ == "__main__":
    asyncio.run(main())
