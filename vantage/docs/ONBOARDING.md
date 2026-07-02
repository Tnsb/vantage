# Onboarding (best-effort quickstart — §3.1)

New here? Read [`../../docs/VANTAGE_SPEC.md`](../../docs/VANTAGE_SPEC.md) first, then this.

## Setup
1. Python 3.12.
2. `cd backend && pip install -e ".[dev]"`
3. `export ANTHROPIC_API_KEY=sk-ant-...` (or `ant auth login`).
4. `../scripts/demo.sh --n 20` — runs 20 synthetic customers against the mock agent.

## Glossary
- **Persona** — a probabilistic customer model. A *spec* (in the YAML library) defines
  behavioral dimensions as Beta distributions; a *sample* is one concrete draw.
- **Persona set** — a named, versioned collection of specs (e.g. `subscription_ecom_cancellation_v1`).
- **Run** — one execution: N conversations of a persona set against one target agent.
- **Adapter** — how the runner reaches the target agent (`mock` or `webhook`).
- **Judge** (week 2) — LLM that scores each conversation in business terms.

## Data / PII (§11)
No PII by design in v1 — conversations are synthetic. If a customer webhook returns real
customer data, we store nothing beyond the agent's reply text.

## Where things live
- Persona engine: `vantage/personas/`
- Runner: `vantage/runner/` (loop in `graph.py`, orchestration in `orchestrator.py`)
- DB models/repo: `vantage/db/`
- API: `vantage/api/`
- Decisions: `docs/DECISIONS/` (write an ADR before deviating from the spec — §15)
