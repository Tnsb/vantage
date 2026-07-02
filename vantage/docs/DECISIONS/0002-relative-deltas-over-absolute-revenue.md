# ADR-0002: Relative before/after deltas over absolute revenue dollars (v1)

**Status:** Accepted (MVP v0.1)

## Context
The product's on-screen numbers — churn-save rate, revenue-at-risk — are produced by
an uncalibrated persona population and an LLM judge. Per §14, outcomes are "directional
until backtested against real conversation data." The first backtest is a post-application
milestone, so the 4-week MVP and the YC demo run on numbers we cannot yet validate against
the real world.

An absolute figure ("$42,000/mo at risk") invites the question "how do you know that's
true?" — which we cannot answer pre-calibration. It also anchors the viewer on a number
we may later have to revise by a large factor.

## Decision
In v1 the report is framed around **relative comparisons**, not absolute truth:
- The headline is a **before/after delta** between two runs of *our own* system (e.g. an
  instruction change moved the price-sensitive segment from 40% → 65% save rate). Because
  both runs use the same (biased) persona population, the population bias largely cancels,
  so the *direction and rough magnitude* of a delta are defensible even without calibration.
- `revenue_at_risk` is displayed as a **relative index** across segments (worst vs. best),
  not absolute dollars.
- The **absolute dollar figure is gated behind the backtest** (§ BACKTEST_PROTOCOL) and is
  not shown in v1.

## Alternatives considered
- **Show absolute dollars with a "directional estimate" caveat.** Rejected: viewers anchor
  on the number regardless of the caveat, and it is the single most challengeable claim in
  the room.
- **Show nothing quantitative until calibrated.** Rejected: kills the demo; relative deltas
  are both honest and compelling.

## Consequences
- The demo narrative becomes "we tell you which change wins and where it fails, before your
  customers do" rather than "we tell you the exact dollar number."
- `reports/aggregate.py` still computes `Σ(monthly_value_usd × churn_signal)` internally, but
  the UI renders it as a normalized index; the raw sum is retained in `aggregate_json` for the
  backtest to later calibrate.
- When calibration lands, absolute dollars can be un-gated without a data-model change.
