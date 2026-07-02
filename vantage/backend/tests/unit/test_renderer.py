"""Renderer output contains scaled quirk/realism instructions. No network. Covers §6.3."""
from __future__ import annotations

import pytest

from vantage.personas.library import load_persona_set
from vantage.personas.renderer import (
    AI_AGENT_PROMPT_V1,
    END_TOKEN,
    PERSONA_PROMPT_V1,
    QUIRK_REGISTRY,
    mandate_ceiling,
    render_persona_prompt,
    unregistered_quirks,
)
from vantage.personas.sampler import sample_persona
from vantage.personas.schema import PersonaSample

PSET_FILE = "subscription_ecom_cancellation_v1.yaml"


@pytest.fixture(scope="module")
def persona_set():
    return load_persona_set(PSET_FILE)


def _sample(persona_set, values, quirks=None):
    spec = persona_set.specs[0]
    return PersonaSample(
        spec_label=spec.label,
        segment=spec.segment,
        seed=1,
        values=values,
        quirks=quirks or [],
        rendered_goal=spec.goal,
    )


def test_high_frustration_injects_clipped_instruction(persona_set):
    sample = _sample(persona_set, {"frustration": 0.9, "urgency": 0.2, "tech_literacy": 0.9})
    prompt = render_persona_prompt(sample, persona_set)
    assert "clipped replies" in prompt


def test_low_tech_literacy_injects_misunderstanding(persona_set):
    sample = _sample(persona_set, {"frustration": 0.1, "urgency": 0.2, "tech_literacy": 0.1})
    prompt = render_persona_prompt(sample, persona_set)
    assert "misunderstand one instruction" in prompt


def test_prompt_carries_end_token_instruction_and_goal(persona_set):
    sample = _sample(persona_set, {"frustration": 0.5, "urgency": 0.5, "tech_literacy": 0.5})
    prompt = render_persona_prompt(sample, persona_set)
    assert END_TOKEN in prompt  # persona is told how to end (§6.3)
    assert sample.rendered_goal in prompt


def test_quirk_keys_render_via_registry(persona_set):
    """Library stores quirk KEYS; the renderer injects the registry's instruction wording,
    never the raw key (§6.3)."""
    sample = _sample(
        persona_set,
        {"frustration": 0.5, "urgency": 0.5, "tech_literacy": 0.5},
        quirks=["names_competitor_and_price"],
    )
    prompt = render_persona_prompt(sample, persona_set)
    assert QUIRK_REGISTRY["names_competitor_and_price"] in prompt
    assert "names_competitor_and_price" not in prompt  # raw key must not leak


def test_unknown_quirk_key_is_skipped_not_leaked(persona_set):
    sample = _sample(
        persona_set,
        {"frustration": 0.5, "urgency": 0.5, "tech_literacy": 0.5},
        quirks=["not_a_real_quirk"],
    )
    prompt = render_persona_prompt(sample, persona_set)
    assert "not_a_real_quirk" not in prompt


def test_every_library_quirk_is_registered(persona_set):
    """Library invariant (§6.3): every quirk key in the set has a registry entry."""
    keys = {q for spec in persona_set.specs for q in spec.behavioral_quirks}
    assert unregistered_quirks(keys) == set()


# --- segment #7: delegated AI buyer-agent (ADR-0006) -----------------------------------------


def _ai_spec(persona_set):
    return next(s for s in persona_set.specs if s.kind == "ai_agent")


def test_v1_1_library_has_ai_delegate_segment(persona_set):
    ai = _ai_spec(persona_set)
    assert ai.label == "delegated_ai_buyer_agent"
    assert ai.segment == "ai_delegate"
    assert persona_set.version == "v1.1"


def test_ai_agent_uses_delegate_template_not_human(persona_set):
    """The delegate discloses it is an assistant — the human 'you are NOT an AI assistant' base
    template must not be used for it (ADR-0006)."""
    ai = _ai_spec(persona_set)
    sample = sample_persona(ai, seed=7)
    prompt = render_persona_prompt(sample, persona_set)
    assert "AI assistant" in prompt
    assert "acting on" in prompt and "account holder" in prompt
    # the human template's key clause must be absent
    assert "NOT an AI assistant" not in prompt


def test_ai_agent_gets_all_quirks_and_no_human_affect_rules(persona_set):
    ai = _ai_spec(persona_set)
    sample = sample_persona(ai, seed=7)
    # sampler gives an AI delegate ALL its quirks (all-on), not a 1-2 subset
    assert sorted(sample.quirks) == sorted(ai.behavioral_quirks)
    prompt = render_persona_prompt(sample, persona_set)
    assert QUIRK_REGISTRY["immune_to_emotional_appeals"] in prompt
    # human affect leakage must not appear
    assert "threaten to leave" not in prompt
    assert "clipped replies" not in prompt


def test_mandate_ceiling_maps_price_sensitivity_to_dollars():
    # 0.90 on a $79 plan -> ~$30/mo (illustrative mapping, ADR-0006)
    assert mandate_ceiling(0.90, 79) == 30
    # stricter mandate -> lower ceiling
    assert mandate_ceiling(0.95, 79) < mandate_ceiling(0.60, 79)


def test_ai_agent_prompt_shows_a_dollar_mandate_ceiling(persona_set):
    ai = _ai_spec(persona_set)
    sample = sample_persona(ai, seed=3)
    prompt = render_persona_prompt(sample, persona_set)
    assert "/month" in prompt and "$" in prompt


def test_human_segments_still_use_human_template(persona_set):
    human = next(s for s in persona_set.specs if s.kind == "human")
    sample = sample_persona(human, seed=1)
    prompt = render_persona_prompt(sample, persona_set)
    assert "NOT an AI assistant" in prompt  # unchanged for segments 1-6


def test_templates_are_distinct():
    assert AI_AGENT_PROMPT_V1 != PERSONA_PROMPT_V1
