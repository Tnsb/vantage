"""Termination rules + cost-cap math. No network. Covers §7.1 and §7.3 cost accounting."""
from __future__ import annotations

from vantage.personas.renderer import END_TOKEN
from vantage.runner import termination
from vantage.telemetry import CostTracker, cost_usd


def test_persona_ended_detects_token():
    assert termination.persona_ended(f"Okay, cancel it. {END_TOKEN}")
    assert not termination.persona_ended("I still want to talk.")


def test_strip_end_token():
    assert termination.strip_end_token(f"Done here.\n{END_TOKEN}") == "Done here."


def test_hit_max_turns():
    assert termination.hit_max_turns(12, 12)
    assert termination.hit_max_turns(13, 12)
    assert not termination.hit_max_turns(11, 12)


def test_cost_usd_haiku():
    # 1M input @ $1, 1M output @ $5
    assert cost_usd("claude-haiku-4-5", 1_000_000, 1_000_000) == 6.0


def test_cost_usd_unknown_model_errs_conservative():
    # unknown model priced at Sonnet-tier so the cap stops sooner
    assert cost_usd("some-unknown-model", 1_000_000, 0) == 3.0


async def test_cost_tracker_over_cap():
    tracker = CostTracker(cap_usd=0.01)
    assert not tracker.over_cap
    await tracker.add("claude-haiku-4-5", 1_000_000, 1_000_000)  # $6
    assert tracker.over_cap
