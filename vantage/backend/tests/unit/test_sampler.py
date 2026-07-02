"""Persona sampling statistics + allocation. No network. Covers §6.2 and §6.4.

§6.2 acceptance: sample 100 draws of one spec; assert stddev of each dimension > 0.05 and
mean within 0.05 of the Beta mean.
"""
from __future__ import annotations

import statistics

import pytest

from vantage.personas.library import load_persona_set
from vantage.personas.sampler import allocate, sample_persona

PSET_FILE = "subscription_ecom_cancellation_v1.yaml"


@pytest.fixture(scope="module")
def persona_set():
    return load_persona_set(PSET_FILE)


def test_distributional_variance(persona_set):
    """§6.2: the same spec must produce visibly different concrete personas across draws."""
    spec = persona_set.specs[0]
    draws = [sample_persona(spec, seed=i) for i in range(100)]
    for dim in spec.dimensions:
        values = [d.values[dim.name] for d in draws]
        stddev = statistics.pstdev(values)
        mean = statistics.fmean(values)
        beta_mean = dim.alpha / (dim.alpha + dim.beta)
        assert stddev > 0.05, f"{dim.name} stddev {stddev:.3f} too low — personas not varying"
        assert abs(mean - beta_mean) < 0.05, f"{dim.name} mean {mean:.3f} off Beta mean {beta_mean:.3f}"


def test_sampling_is_reproducible(persona_set):
    """seed fully determines a sample (§5)."""
    spec = persona_set.specs[0]
    a = sample_persona(spec, seed=42)
    b = sample_persona(spec, seed=42)
    assert a.values == b.values
    assert a.quirks == b.quirks


def test_allocation_sums_to_n_and_covers_all_specs(persona_set):
    """§6.4: allocation apportions exactly N and never silently drops a spec to zero at N=250."""
    n = 250
    specs = allocate(persona_set, n)
    assert len(specs) == n
    from collections import Counter

    counts = Counter(s.label for s in specs)
    # every spec is represented, and every one clears the n>=20 small-sample guard (§9.1)
    for spec in persona_set.specs:
        assert counts[spec.label] >= 20, f"{spec.label} only got {counts[spec.label]} (<20)"


def test_allocation_small_n_still_sums(persona_set):
    specs = allocate(persona_set, 7)
    assert len(specs) == 7
