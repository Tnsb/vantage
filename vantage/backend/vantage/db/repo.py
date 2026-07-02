"""Repository functions. All DB access goes through here (§3, §5).

Enforces the transcript append-only / status invariants (§5) at the write boundary.
"""
from __future__ import annotations

from sqlalchemy import select

from .models import (
    Agent,
    Conversation,
    Persona,
    PersonaSetRow,
    Report,
    Run,
)
from .session import Session


async def create_agent(**kwargs: object) -> Agent:
    async with Session() as s:
        agent = Agent(**kwargs)  # type: ignore[arg-type]
        s.add(agent)
        await s.commit()
        await s.refresh(agent)
        return agent


async def create_persona_set(**kwargs: object) -> PersonaSetRow:
    async with Session() as s:
        row = PersonaSetRow(**kwargs)  # type: ignore[arg-type]
        s.add(row)
        await s.commit()
        await s.refresh(row)
        return row


async def create_run(**kwargs: object) -> Run:
    async with Session() as s:
        run = Run(**kwargs)  # type: ignore[arg-type]
        s.add(run)
        await s.commit()
        await s.refresh(run)
        return run


async def get_run(run_id: str) -> Run | None:
    async with Session() as s:
        return await s.get(Run, run_id)


async def set_run_status(run_id: str, status: str) -> None:
    async with Session() as s:
        run = await s.get(Run, run_id)
        if run is not None:
            run.status = status
            await s.commit()


async def finalize_run(run_id: str, *, status: str, cost_usd: float, partial: bool) -> None:
    async with Session() as s:
        run = await s.get(Run, run_id)
        if run is None:
            return
        run.status = status
        run.cost_usd = cost_usd
        cfg = dict(run.config_json or {})
        cfg["partial"] = partial
        run.config_json = cfg
        await s.commit()


async def add_personas(rows: list[Persona]) -> None:
    async with Session() as s:
        s.add_all(rows)
        await s.commit()


async def create_queued_conversations(rows: list[Conversation]) -> None:
    async with Session() as s:
        s.add_all(rows)
        await s.commit()


async def incomplete_conversations(run_id: str) -> list[Conversation]:
    """Conversations for a run that still need to be run (crash-safe resume, §7.3)."""
    async with Session() as s:
        result = await s.execute(
            select(Conversation).where(
                Conversation.run_id == run_id,
                Conversation.status.in_(["queued", "running"]),
            )
        )
        return list(result.scalars().all())


async def get_persona(persona_id: str) -> Persona | None:
    async with Session() as s:
        return await s.get(Persona, persona_id)


async def complete_conversation(
    conversation_id: str,
    *,
    transcript: list[dict],
    turn_count: int,
    ended_reason: str,
    status: str,
) -> None:
    """Write the final transcript once. Enforces append-only: refuses to mutate a conversation
    that is already 'complete' (§5)."""
    async with Session() as s:
        conv = await s.get(Conversation, conversation_id)
        if conv is None:
            return
        if conv.status == "complete":
            raise ValueError(
                f"conversation {conversation_id} is complete; transcript is append-only (§5)"
            )
        conv.transcript_json = transcript
        conv.turn_count = turn_count
        conv.ended_reason = ended_reason
        conv.status = status
        await s.commit()


async def mark_conversation_running(conversation_id: str) -> None:
    async with Session() as s:
        conv = await s.get(Conversation, conversation_id)
        if conv is not None and conv.status != "complete":
            conv.status = "running"
            await s.commit()


async def upsert_report(run_id: str, aggregate_json: dict) -> Report:
    async with Session() as s:
        existing = await s.execute(select(Report).where(Report.run_id == run_id))
        report = existing.scalar_one_or_none()
        if report is None:
            report = Report(run_id=run_id, aggregate_json=aggregate_json)
            s.add(report)
        else:
            report.aggregate_json = aggregate_json
        await s.commit()
        await s.refresh(report)
        return report
