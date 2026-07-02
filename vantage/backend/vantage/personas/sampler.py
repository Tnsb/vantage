"""Distributional sampling + allocation. Implements §6.2 and the §6.4 allocation weights.

Each dimension is drawn from its Beta distribution with a per-persona seed. The SAME
PersonaSpec must produce visibly different concrete personas across draws (§6.2) — this is
the core differentiator. Sampling is deterministic given (spec, seed): seed + persona_set
version fully determine a sample (§5).
"""
from __future__ import annotations

import numpy as np

from .library import PersonaSet
from .schema import PersonaSample, PersonaSpec


def sample_persona(spec: PersonaSpec, seed: int) -> PersonaSample:
    """Draw one concrete PersonaSample from a spec, reproducibly from `seed`."""
    rng = np.random.default_rng(seed)
    values = {
        dim.name: float(rng.beta(dim.alpha, dim.beta)) for dim in spec.dimensions
    }
    if spec.kind == "ai_agent":
        # An AI delegate's quirks are all-on core behaviors, not a flavor pool — include them all
        # so the persona stays coherent (ADR-0006). No subsampling.
        quirks = list(spec.behavioral_quirks)
    else:
        # Sample 1-2 quirks from the spec's pool (§6.3), deterministically.
        n_quirks = int(rng.integers(1, 3)) if spec.behavioral_quirks else 0
        n_quirks = min(n_quirks, len(spec.behavioral_quirks))
        quirk_idx = rng.choice(len(spec.behavioral_quirks), size=n_quirks, replace=False) \
            if n_quirks else []
        quirks = [spec.behavioral_quirks[i] for i in sorted(int(i) for i in quirk_idx)]
    return PersonaSample(
        spec_label=spec.label,
        segment=spec.segment,
        seed=seed,
        values=values,
        quirks=quirks,
        rendered_goal=spec.goal,
    )


def allocate(persona_set: PersonaSet, n: int) -> list[PersonaSpec]:
    """Apportion N conversations across specs by weight (§6.4). Returns a list of length N of
    the specs to sample, largest-remainder rounding so counts sum to exactly N and no weighted
    spec is silently dropped to zero."""
    specs = persona_set.specs
    total_w = sum(s.weight for s in specs)
    raw = [(s, s.weight / total_w * n) for s in specs]
    counts = {s.label: int(x) for s, x in raw}
    # Distribute the remainder to the largest fractional parts.
    remainder = n - sum(counts.values())
    frac_order = sorted(raw, key=lambda t: t[1] - int(t[1]), reverse=True)
    for i in range(remainder):
        counts[frac_order[i % len(frac_order)][0].label] += 1
    out: list[PersonaSpec] = []
    for s in specs:
        out.extend([s] * counts[s.label])
    return out
