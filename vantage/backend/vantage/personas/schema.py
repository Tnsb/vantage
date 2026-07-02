"""Persona schemas. Implements §6.1.

A behavioral dimension is a *distribution*, not a fixed value (§6.2) — that distributional
variance is the core differentiator and must not be shortcut.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DimensionName = Literal[
    "price_sensitivity", "urgency", "brand_loyalty", "tech_literacy", "frustration"
]

PersonaKind = Literal["human", "ai_agent"]


class DimensionSpec(BaseModel):
    """A behavioral dimension as a distribution, not a fixed value."""

    name: DimensionName
    dist: Literal["beta"] = "beta"  # v1: Beta only
    alpha: float
    beta: float


class PersonaSpec(BaseModel):
    """Defined in YAML library files (§6.4)."""

    label: str  # "price_sensitive_smb_admin"
    segment: str  # reporting segment key
    narrative: str  # 2-3 sentence backstory template
    goal: str  # e.g. "cancel subscription due to budget cuts"
    dimensions: list[DimensionSpec]
    behavioral_quirks: list[str]  # human: sampled subset (§6.3); ai_agent: all-on core behaviors
    monthly_value_usd: float  # for the revenue-at-risk estimate
    weight: float = 1.0  # allocation weight across N conversations (§6.4)
    # Discriminates human personas (anti-cooperative human brief) from delegated AI buyer-agents
    # (an AI assistant acting on a principal's behalf). Selects the renderer's base prompt and the
    # report's human/AI split. Default keeps segments 1-6 unchanged. See ADR-0006.
    kind: PersonaKind = "human"


class PersonaSample(BaseModel):
    """A concrete draw, stored per-persona row (§5). Reproducible from spec_label+seed."""

    spec_label: str
    segment: str
    seed: int
    values: dict[str, float] = Field(default_factory=dict)  # dimension -> sampled value in [0,1]
    quirks: list[str] = Field(default_factory=list)
    rendered_goal: str = ""
