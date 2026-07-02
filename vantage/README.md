# Vantage

Pre-deployment business-impact simulator for customer-facing AI chat agents.
See [`../docs/VANTAGE_SPEC.md`](../docs/VANTAGE_SPEC.md) for the authoritative build spec and
[`../PROJECT_SUMMARY.md`](../PROJECT_SUMMARY.md) for the one-page overview.

## Week-1 status

Shipping now (§13, week 1): **persona engine + simulation runner + mock agent**. You can run
hundreds of anti-cooperative synthetic customers against the built-in mock retention agent and
land the transcripts in a database.

- Persona engine — distributional Beta sampling (§6.2), anti-cooperative rendering (§6.3), a
  6-spec v1 library with allocation weights (§6.4).
- Runner — thin 2-node conversation loop (§7.1, ADR-0005), webhook + mock adapters (§7.2),
  asyncio orchestrator with a hard cost cap and crash-safe resume (§7.3).
- Judge (§8), reports (§9), and the frontend (§9.3) land in weeks 2–3.

## Quickstart — run the demo in < 10 minutes

Requires Python 3.12 and an Anthropic API key.

```bash
# put your key in the git-ignored backend/.env (ANTHROPIC_API_KEY=sk-ant-...),
# or export it, or use `ant auth login`:
cd vantage
./scripts/demo.sh --n 20
```

That seeds a 20-conversation run against the mock agent, executes it end-to-end, and prints a
summary (completed count, ended-reason breakdown, cost ~$0.15). The database defaults to a local
SQLite file (`backend/vantage.db`); no Postgres needed for the demo (ADR-0005).

**Results land in three places** (all git-ignored): the **database** (`conversations`/`runs`
tables — the source of truth), a per-run **log** at `logs/run-<id>.jsonl`, and — on demand — a
readable **export**:

```bash
cd backend && python -m vantage.export <run_id>   # → exports/run-<id>.{json,md,html}
```

Open the generated `.html` in a browser for a **run viewer** — per-segment breakdown of how
conversations ended (natural end / stuck at turn limit / error) + collapsible transcripts. It's
the human "observe & spot patterns" view until the week-3 report lands.

Before/after demo (the week-3 centerpiece, runnable now at the CLI level):

```bash
./scripts/demo.sh --n 20 --variant before
./scripts/demo.sh --n 20 --variant after     # improved mock-agent instructions
```

### Point at Supabase Postgres (production)

```bash
export DATABASE_URL='postgresql+asyncpg://USER:PASS@HOST:5432/postgres'
```

`backend/vantage/db/schema.sql` is the Postgres canonical schema.

### Cost note (§7.3)

A 20-conversation demo run costs well under a dollar. A full 250-conversation run (the
north-star demo) is dominated by the week-2 Sonnet judge; keep the `--cost-cap-usd` override in
mind so a demo run doesn't trip the $5 default cap and go `partial`.

## Run the API

```bash
cd backend
uvicorn vantage.api.main:app --reload
# POST /runs {"n": 20}  -> {"run_id": ...};  GET /runs/{id} for status
```

## Tests

```bash
cd backend
pip install -e ".[dev]"
pytest            # unit tests are network-free; integration mocks the LLM
ruff check . && mypy vantage
```

## Ethics (§12)

Simulations run ONLY against endpoints you own or are authorized in writing to test. The demo
runs against our own `mock.py` — never point the runner at a third-party production bot.
