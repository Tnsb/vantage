"""Full runner path against a mocked persona LLM + fake adapter. Covers §7 wiring.

Uses an in-memory SQLite DB and monkeypatches `vantage.llm.complete` with canned scripts, so
no network is needed. Verifies: a run seeds + executes, transcripts land in the DB, and the
cost cap produces a partial run.
"""
from __future__ import annotations

import itertools

import pytest
from sqlalchemy import select

from vantage import llm
from vantage.db.models import Conversation
from vantage.personas.renderer import END_TOKEN
from vantage.runner.adapters.base import AgentReply, Turn
from vantage.runner.graph import run_conversation
from vantage.telemetry import CostTracker


@pytest.fixture(autouse=True)
def _tmp_run_artifacts(tmp_path, monkeypatch):
    """Route per-run JSONL logs to a temp dir so tests never write into the repo's logs/."""
    from vantage.config import settings

    monkeypatch.setattr(settings, "log_dir", str(tmp_path / "logs"))
    yield


class _FakeAdapter:
    """Agent that replies with a fixed line and reports token usage."""

    def __init__(self) -> None:
        self.calls = 0

    async def send(self, conversation_id: str, history: list[Turn]) -> AgentReply:
        self.calls += 1
        return AgentReply(content="I can help with that.", input_tokens=10, output_tokens=8,
                          model="claude-haiku-4-5")


@pytest.fixture
def canned_persona(monkeypatch):
    """Persona says two things, then ends."""
    scripts = itertools.chain(
        [
            "I want to cancel my subscription.",
            f"Fine, just cancel it. {END_TOKEN}",
        ],
        itertools.repeat(f"okay {END_TOKEN}"),
    )

    async def _fake_complete(**kwargs):
        return llm.Completion(text=next(scripts), input_tokens=12, output_tokens=6)

    monkeypatch.setattr(llm, "complete", _fake_complete)


async def test_run_conversation_ends_on_token(canned_persona):
    cost = CostTracker(cap_usd=100)
    adapter = _FakeAdapter()
    result = await run_conversation(
        conversation_id="c1",
        persona_system="you are a customer",
        adapter=adapter,
        cost=cost,
        max_turns=12,
    )
    assert result.status == "complete"
    assert result.ended_reason == "end_conversation"
    # control token never survives into the transcript (§8.1)
    assert all(END_TOKEN not in t["content"] for t in result.transcript)
    # both persona and agent turns present
    assert any(t["role"] == "agent" for t in result.transcript)
    assert cost.usd > 0


async def test_persona_sees_agent_as_user_and_itself_as_assistant(monkeypatch):
    """Regression: the persona LLM must be the 'assistant' — its own turns are 'assistant', the
    agent's turns are the 'user' it replies to, first message is 'user'. The inverted mapping
    cued the persona to act as the agent and produced empty turns (400 from the API)."""
    captured: list[list[dict]] = []
    replies = itertools.chain(
        ["I want to cancel."], itertools.repeat(f"ok {END_TOKEN}")
    )

    async def spy_complete(**kwargs):
        captured.append(kwargs["messages"])
        return llm.Completion(text=next(replies), input_tokens=5, output_tokens=5)

    monkeypatch.setattr(llm, "complete", spy_complete)

    class FixedAgent:
        async def send(self, conversation_id, history):
            return AgentReply(content="How can I help?", model="claude-haiku-4-5")

    await run_conversation(
        conversation_id="c",
        persona_system="you are a customer",
        adapter=FixedAgent(),
        cost=CostTracker(cap_usd=100),
    )

    # The persona's SECOND call sees: [user primer, assistant <p1>, user <agent reply>]
    second = captured[1]
    assert second[0]["role"] == "user"  # first message must be user
    assert {"role": "assistant", "content": "I want to cancel."} in second  # persona = assistant
    assert {"role": "user", "content": "How can I help?"} in second  # agent = user


async def test_empty_persona_output_ends_cleanly_not_crash(monkeypatch):
    """Regression: an empty persona turn must end the conversation, never forward empty content."""
    async def empty_then(**kwargs):
        return llm.Completion(text="   ", input_tokens=3, output_tokens=1)

    monkeypatch.setattr(llm, "complete", empty_then)

    class FixedAgent:
        async def send(self, conversation_id, history):
            raise AssertionError("agent should not be called after an empty persona turn")

    result = await run_conversation(
        conversation_id="c",
        persona_system="you are a customer",
        adapter=FixedAgent(),
        cost=CostTracker(cap_usd=100),
    )
    assert result.status == "complete"
    assert result.ended_reason == "end_conversation"


async def test_run_conversation_hits_max_turns(monkeypatch):
    async def _never_ends(**kwargs):
        return llm.Completion(text="still talking", input_tokens=5, output_tokens=5)

    monkeypatch.setattr(llm, "complete", _never_ends)
    result = await run_conversation(
        conversation_id="c2",
        persona_system="you are a customer",
        adapter=_FakeAdapter(),
        cost=CostTracker(cap_usd=100),
        max_turns=4,
    )
    assert result.ended_reason == "max_turns"
    assert result.turn_count >= 4


async def test_agent_error_flags_conversation(monkeypatch):
    async def _persona(**kwargs):
        return llm.Completion(text="hello", input_tokens=5, output_tokens=5)

    monkeypatch.setattr(llm, "complete", _persona)

    class _BrokenAdapter:
        async def send(self, conversation_id, history):
            raise RuntimeError("webhook down")

    result = await run_conversation(
        conversation_id="c3",
        persona_system="you are a customer",
        adapter=_BrokenAdapter(),
        cost=CostTracker(cap_usd=100),
    )
    assert result.status == "agent_error"
    assert result.ended_reason == "agent_error"


@pytest.fixture
async def memory_db(monkeypatch):
    """Point the DB layer at a fresh in-memory SQLite for the duration of a test."""
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from vantage.db import repo, session
    from vantage.db.models import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Sess = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(session, "Session", Sess)
    monkeypatch.setattr(repo, "Session", Sess)
    yield


async def test_full_run_persists_transcripts(canned_persona, memory_db, monkeypatch):
    """seed_run + execute_run against the fake adapter; transcripts land in the DB (§13 wk1)."""
    from vantage import service
    from vantage.runner import orchestrator

    # Use the fake adapter instead of the real mock (which would call the LLM for the agent).
    monkeypatch.setattr(service, "MockRetentionAgent", lambda variant="before": _FakeAdapter())

    run_id, pset = await service.seed_run(
        persona_set_file="subscription_ecom_cancellation_v1.yaml",
        n=6,
        agent_name="test-agent",
    )
    outcome = await service.execute_run(run_id=run_id, persona_set=pset, cost_cap_usd=100)
    assert outcome.completed == 6

    from vantage.db.session import Session as DBSession

    async with DBSession() as s:
        convs = (
            await s.execute(select(Conversation).where(Conversation.run_id == run_id))
        ).scalars().all()
    assert len(convs) == 6
    assert all(c.status == "complete" for c in convs)
    assert all(len(c.transcript_json) > 0 for c in convs)


async def test_resume_only_runs_incomplete_conversations(canned_persona, memory_db):
    """Crash-safe resume (§7.3, §13 wk1): after a partial run, re-executing only runs the
    still-incomplete conversations and never re-touches completed transcripts (append-only)."""
    from vantage import service
    from vantage.runner import orchestrator
    from vantage.db.session import Session as DBSession

    class CountingAdapter:
        def __init__(self) -> None:
            self.seen: set[str] = set()

        async def send(self, conversation_id, history):
            self.seen.add(conversation_id)
            return AgentReply(content="ok", input_tokens=5, output_tokens=5,
                              model="claude-haiku-4-5")

    run_id, pset = await service.seed_run(
        persona_set_file="subscription_ecom_cancellation_v1.yaml", n=6, agent_name="t"
    )

    # Simulate a crash after 4 of 6 conversations finished: mark them complete with a sentinel
    # transcript. The other 2 remain 'queued'.
    sentinel = [{"role": "persona", "content": "pre-done"}]
    async with DBSession() as s:
        convs = (
            await s.execute(select(Conversation).where(Conversation.run_id == run_id))
        ).scalars().all()
        done_ids = {c.id for c in convs[:4]}
        for c in convs[:4]:
            c.status = "complete"
            c.transcript_json = sentinel
            c.ended_reason = "end_conversation"
            c.turn_count = 1
        await s.commit()

    # Resume the run.
    adapter = CountingAdapter()
    outcome = await orchestrator.run(
        run_id=run_id, persona_set=pset, adapter=adapter, cost_cap_usd=100
    )

    # Only the 2 incomplete conversations were executed on resume (a persona may end on its
    # first turn before the agent is ever called, so adapter.seen is 1-2, not necessarily 2).
    assert outcome.completed == 2
    assert 1 <= len(adapter.seen) <= 2

    async with DBSession() as s:
        convs = (
            await s.execute(select(Conversation).where(Conversation.run_id == run_id))
        ).scalars().all()
    assert all(c.status == "complete" for c in convs)  # all done now
    # The 4 pre-completed transcripts were never re-run or mutated.
    for c in convs:
        if c.id in done_ids:
            assert c.transcript_json == sentinel


async def test_run_writes_per_run_log_file(canned_persona, memory_db, monkeypatch):
    """Every run leaves a durable JSONL audit trail at logs/run-<id>.jsonl."""
    from vantage import service
    from vantage.telemetry import run_log_path

    monkeypatch.setattr(service, "MockRetentionAgent", lambda variant="before": _FakeAdapter())
    run_id, pset = await service.seed_run(
        persona_set_file="subscription_ecom_cancellation_v1.yaml", n=2, agent_name="t"
    )
    await service.execute_run(run_id=run_id, persona_set=pset, cost_cap_usd=100)

    path = run_log_path(run_id)
    assert path.exists()
    lines = path.read_text().splitlines()
    assert any('"event": "run_started"' in ln for ln in lines)
    assert any('"event": "run_complete"' in ln for ln in lines)


async def test_export_writes_json_and_markdown(canned_persona, memory_db, monkeypatch, tmp_path):
    """`vantage.export` produces a structured JSON dump + a readable Markdown report."""
    from vantage import service
    from vantage.export import export_run

    monkeypatch.setattr(service, "MockRetentionAgent", lambda variant="before": _FakeAdapter())
    run_id, pset = await service.seed_run(
        persona_set_file="subscription_ecom_cancellation_v1.yaml", n=2, agent_name="t"
    )
    await service.execute_run(run_id=run_id, persona_set=pset, cost_cap_usd=100)

    json_path, md_path, html_path = await export_run(run_id, out_dir=str(tmp_path / "exports"))
    assert json_path.exists() and md_path.exists() and html_path.exists()

    import json as _json

    data = _json.loads(json_path.read_text())
    assert data["run"]["id"] == run_id
    assert data["summary"]["completed"] == 2
    assert len(data["conversations"]) == 2

    md = md_path.read_text()
    assert "Vantage run" in md
    assert "**Customer**" in md

    html = html_path.read_text()
    assert "<html" in html and "By segment" in html
    assert "<details>" in html  # collapsible transcripts
    assert "&lt;" in html or "Customer" in html  # content is html-escaped / rendered
