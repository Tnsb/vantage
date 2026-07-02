# ADR-0003: Judge consistency benchmark as a manual check, not a CI-blocking gate (v1)

**Status:** Accepted (MVP v0.1)

## Context
§8.3 originally specified the judge consistency benchmark (N=10 runs × 12 golden
transcripts, with per-field agreement thresholds) as a **CI-enforced gate from week 2**.
Building and stabilizing that gate — golden set authoring, live-Sonnet nightly infra,
threshold tuning against a moving rubric — realistically consumes 3–4 days of a 4-week
solo sprint, and a flaky live-LLM gate blocking PRs would stall the build.

The rigor the benchmark represents is real and stays on the roadmap. The question is only
whether it *blocks merges* during the sprint.

## Decision
For v1:
- The consistency benchmark is a **script you run and review** (`scripts/consistency_bench.py`),
  not a CI-blocking gate.
- The golden set starts at **6 transcripts** (see §10), expanding to 12 post-sprint.
- The thresholds in §8.3 remain the **targets**; the rule "tighten the rubric, don't loosen
  the thresholds" still holds.
- CI runs lint + typecheck + unit + mocked integration only. Golden/consistency runs nightly
  and **logs** failures (pings, does not block).

## Alternatives considered
- **Keep the CI gate as specified.** Rejected for v1 on time/flakiness grounds; revisit
  post-funding when the rubric is stable and infra can absorb a live-LLM nightly gate.
- **Drop the benchmark entirely for v1.** Rejected: judge consistency is core credibility;
  we keep the measurement, we just don't block on it yet.

## Consequences
- Week-2 acceptance criteria (§13) change: booleans ≥ 5/6 correct on the v1 golden set;
  consistency check run and reviewed, not blocking.
- Re-promoting the benchmark to a CI gate later requires only flipping the nightly job to
  blocking and expanding the golden set — no code redesign.
