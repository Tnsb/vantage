"""SQLAlchemy models. Mirror §5 exactly.

Portable types + Python-generated UUIDs so the same models run on SQLite (dev default) and
Supabase Postgres (prod) unchanged — see ADR-0005. `db/schema.sql` is the Postgres canonical.

Invariants the code must enforce (§5):
- transcripts are append-only; never mutated after conversations.status = 'complete'
- judgments.judge_prompt_version is written on every judgment; reports refuse to aggregate
  across different judge versions (§5, week 2)
- personas.seed + persona_sets.version fully determine a sample (the sample, not the run)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    name: Mapped[str] = mapped_column(String)
    adapter: Mapped[str] = mapped_column(String)  # 'webhook' | 'mock'
    endpoint_url: Mapped[str | None] = mapped_column(String, nullable=True)
    headers_json: Mapped[dict] = mapped_column(JSON, default=dict)
    instructions_note: Mapped[str | None] = mapped_column(Text, nullable=True)  # authz source (§12)


class PersonaSetRow(Base):
    __tablename__ = "persona_sets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    name: Mapped[str] = mapped_column(String)
    version: Mapped[str] = mapped_column(String)
    yaml_source: Mapped[str] = mapped_column(Text)
    dims_json: Mapped[dict] = mapped_column(JSON, default=dict)


class Persona(Base):
    __tablename__ = "personas"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    persona_set_id: Mapped[str] = mapped_column(ForeignKey("persona_sets.id"))
    label: Mapped[str] = mapped_column(String)
    sample_json: Mapped[dict] = mapped_column(JSON)  # PersonaSample (concrete values)
    seed: Mapped[int] = mapped_column(Integer)


class Run(Base):
    __tablename__ = "runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"))
    persona_set_id: Mapped[str] = mapped_column(ForeignKey("persona_sets.id"))
    n_conversations: Mapped[int] = mapped_column(Integer)
    # queued | running | judging | complete | failed
    status: Mapped[str] = mapped_column(String, default="queued")
    config_json: Mapped[dict] = mapped_column(JSON, default=dict)  # holds partial=true if capped
    cost_usd: Mapped[float] = mapped_column(Numeric, default=0)
    baseline_run_id: Mapped[str | None] = mapped_column(
        ForeignKey("runs.id"), nullable=True
    )


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    # queued | running | complete | agent_error | persona_error
    status: Mapped[str] = mapped_column(String, default="queued")
    ended_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    turn_count: Mapped[int] = mapped_column(Integer, default=0)
    transcript_json: Mapped[list] = mapped_column(JSON, default=list)  # canonical; append-only


class Judgment(Base):
    __tablename__ = "judgments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id"), unique=True
    )
    result_json: Mapped[dict] = mapped_column(JSON)
    judge_model: Mapped[str] = mapped_column(String)
    judge_prompt_version: Mapped[str] = mapped_column(String)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), unique=True)
    aggregate_json: Mapped[dict] = mapped_column(JSON)
    generated_at: Mapped[datetime] = mapped_column(default=_now)
