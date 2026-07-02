# Vantage — Technical Specification (MVP v0.1)

**Pre-deployment business-impact simulator for customer-facing AI chat agents.**
Audience: coding agent + any engineer onboarding to the project.
Status: authoritative build spec for the 4-week MVP. Voice is out of scope (roadmap v2: prosody-aware judging of historical calls; see §14).

---

## 1. Product summary (context for every task)

Vantage runs a customer's AI chat agent against a **parametric population of behavioral customer personas** across hundreds of multi-turn conversations, then produces a **one-page business outcome report**: predicted conversion / churn-save rate by segment, escalation rate, the exact turn where each segment is lost, and before/after deltas for any agent change.

**We are NOT building:** an observability dashboard, a trace viewer, a generic eval platform, voice simulation, a judgment graph (roadmap), auth/SSO beyond basic API keys, or multi-tenant billing.

**North-star demo (must work end-to-end, unassisted, in <10 min):**
endpoint URL in → 250-persona simulation → segment report out, with a re-run after an agent instruction change showing a measured before/after delta.

---

## 2. Architecture

```
                        ┌────────────────────────────────────────────┐
                        │                  Frontend (React/Vite)      │
                        │  RunLauncher · RunProgress · SegmentReport  │
                        └───────────────▲────────────────────────────┘
                                        │ REST + SSE
┌─────────────┐   sample   ┌────────────┴───────────┐   score   ┌──────────────┐
│ Persona     │──────────► │  Simulation Runner      │─────────►│ Outcome Judge │
│ Engine      │  personas  │  (asyncio + LangGraph)  │ transcript│ (Sonnet)      │
│ (Pydantic)  │            │  persona LLM = Haiku    │           └──────┬───────┘
└─────────────┘            └──────────┬──────────────┘                  │
                                      │ HTTP webhook                    │ JSON
                                      ▼                                 ▼
                            ┌──────────────────┐            ┌──────────────────┐
                            │ Target Agent      │            │  Aggregator →     │
                            │ (customer system) │            │  Segment Report   │
                            └──────────────────┘            └────────┬─────────┘
                                                                     ▼
                                                          Supabase (Postgres)
```

Everything persists to Postgres (via Supabase). The runner and judge are stateless workers; a run can be resumed from the DB.

---

## 3. Repository layout (monorepo)

```
vantage/
├── README.md                  # quickstart: run the demo in <10 min (see §13)
├── docs/
│   ├── ONBOARDING.md          # new-engineer guide: setup, first PR, glossary
│   ├── ARCHITECTURE.md        # prose version of §2 with sequence diagrams
│   ├── DECISIONS/             # ADRs, one file per decision (template below)
│   │   └── 0001-chat-only-scope.md
│   ├── JUDGE_RUBRIC.md        # human-readable scoring rubric (source of truth)
│   └── BACKTEST_PROTOCOL.md   # calibration protocol (written wk4, executed later)
├── backend/
│   ├── pyproject.toml         # uv-managed; python 3.12
│   ├── vantage/
│   │   ├── __init__.py
│   │   ├── config.py          # pydantic-settings; all env vars declared here
│   │   ├── personas/
│   │   │   ├── schema.py      # PersonaSpec, PersonaSample (Pydantic v2)
│   │   │   ├── library/       # YAML persona-set definitions (versioned)
│   │   │   │   └── subscription_ecom_cancellation_v1.yaml
│   │   │   ├── sampler.py     # distributions → concrete PersonaSample
│   │   │   └── renderer.py    # PersonaSample → persona system prompt
│   │   ├── runner/
│   │   │   ├── graph.py       # LangGraph conversation state machine
│   │   │   ├── adapters/      # target-agent connectors
│   │   │   │   ├── base.py    # AgentAdapter protocol
│   │   │   │   ├── webhook.py # generic JSON webhook (primary)
│   │   │   │   └── mock.py    # built-in fake SaaS retention agent (demo/tests)
│   │   │   ├── orchestrator.py# asyncio fan-out, concurrency, cost caps, resume
│   │   │   └── termination.py # end-of-conversation detection rules
│   │   ├── judge/
│   │   │   ├── schema.py      # JudgmentResult (structured output contract)
│   │   │   ├── prompts.py     # judge prompt; MUST mirror docs/JUDGE_RUBRIC.md
│   │   │   ├── judge.py       # Sonnet call w/ structured output + retries
│   │   │   └── consistency.py # benchmark harness (§7.3)
│   │   ├── reports/
│   │   │   ├── aggregate.py   # segment rollups, drop-off turns, revenue-at-risk
│   │   │   └── diff.py        # before/after comparison between two runs
│   │   ├── api/
│   │   │   ├── main.py        # FastAPI app factory
│   │   │   ├── routes/        # runs.py, personas.py, reports.py, health.py
│   │   │   └── sse.py         # run-progress event stream
│   │   ├── db/
│   │   │   ├── models.py      # SQLAlchemy models (mirror §5 exactly)
│   │   │   ├── migrations/    # alembic
│   │   │   └── repo.py        # all DB access goes through repository functions
│   │   ├── telemetry.py       # token/cost accounting, structured logging + per-run JSONL
│   │   ├── cli.py             # demo runner (backs scripts/demo.sh)
│   │   └── export.py          # `python -m vantage.export <run_id>` → JSON + Markdown + HTML viewer
│   └── tests/
│       ├── unit/              # no network; mock LLM clients
│       ├── integration/       # runner ↔ mock agent, judge on golden transcripts
│       └── golden/            # golden transcripts + expected judgments (§10)
├── frontend/
│   ├── package.json           # React 18 + Vite + TS; Tailwind; recharts
│   └── src/
│       ├── pages/             # Launch.tsx, Run.tsx, Report.tsx, Compare.tsx
│       ├── components/        # SegmentBarChart, DropOffTurnChart, MetricCard
│       └── api/client.ts      # typed API client (generated from OpenAPI)
├── scripts/
│   ├── demo.sh                # one command: seed → run 250 sims vs mock agent → open report
│   └── consistency_bench.py   # CLI wrapper for judge consistency benchmark
└── .github/workflows/ci.yml   # lint, typecheck, unit + integration tests
```

**ADR template** (`docs/DECISIONS/NNNN-title.md`): Context / Decision / Alternatives considered / Consequences. Every non-obvious technical choice gets one. The coding agent must write an ADR when it deviates from this spec.

### 3.1 v1 scope cuts (realistic 4-week solo sprint)
The layout above is the *target* shape. For the MVP we deliberately defer team-hygiene work
that earns its keep only after funding. Deferred in v1 (not removed from the roadmap):
- **DB migrations:** use a single re-appliable `db/schema.sql` instead of alembic. Zero
  production data exists; migration discipline is post-sprint work.
- **Golden set + consistency gate:** start at 6 golden transcripts; run the consistency
  benchmark as a manual script, not a CI-blocking gate (ADR-0003).
- **Typed client generation:** hand-write `api/client.ts`; skip OpenAPI codegen tooling in v1.
- **ADR-for-every-decision / outsider-verified ONBOARDING:** write ADRs only for the
  decisions that change this spec; ONBOARDING.md is a best-effort quickstart, not a gated
  deliverable.
- **Printable report CSS:** the on-screen one-pager and the Compare view are the demo; a
  print stylesheet is deferred.
What is **not** cut (this is the moat/credibility): anti-cooperative persona rendering (§6.3),
the distributional-variance test (§6.2), and judge rubric discipline (§8.2).

---

## 4. Tech stack (pinned intent, not exact versions)

| Layer | Choice | Notes |
|---|---|---|
| Language | Python 3.12 (backend), TypeScript (frontend) | uv for Python deps |
| API | FastAPI + uvicorn | OpenAPI schema is the frontend contract |
| Orchestration | LangGraph (conversation loop) + asyncio (fan-out) | keep LangGraph usage thin — a simple 2-node loop; do not build abstractions on it. **Week-1 scaffold ships the 2-node loop as a plain async loop (LangGraph deferred, ADR-0005)**; revisit if the loop gains branches |
| Persona LLM | Claude Haiku (cheap, fast) | model string from config, never hardcoded |
| Judge LLM | Claude Sonnet | structured outputs (JSON schema enforced) |
| DB | Supabase Postgres | plain SQLAlchemy; single `schema.sql` in v1 (alembic deferred, §3.1); do NOT use Supabase client-side magic; treat it as Postgres. **`DATABASE_URL` defaults to local SQLite for zero-setup dev/demo (ADR-0005)**; point at Supabase for shared/prod — portable types, no code change |
| Judge/persona temp | judge = 0; persona = 0.9 (config) | judge pinned for consistency; persona kept high for behavioral variance |
| Frontend | React + Vite + TS + Tailwind + recharts | one-page report is the product; invest polish here |
| Streaming | SSE | run progress events |
| Testing | pytest, respx (HTTP mocking), vitest | LLM calls mocked in unit tests |
| Lint/type | ruff, mypy (strict on `personas/`, `judge/`, `reports/`), eslint | CI-gated |

Rule: **no additional frameworks without an ADR.** Complexity budget is tiny; this ships in 4 weeks.

---

## 5. Data model (Postgres)

All tables get `id uuid pk default gen_random_uuid()`, `created_at timestamptz default now()`.

```sql
agents            (name text, adapter text, endpoint_url text, headers_json jsonb,
                   instructions_note text)         -- customer's agent under test
persona_sets      (name text, version text, yaml_source text, dims_json jsonb)
personas          (persona_set_id fk, label text, sample_json jsonb, seed int)
                   -- one row per SAMPLED persona (concrete values), reproducible via seed
runs              (agent_id fk, persona_set_id fk, n_conversations int,
                   status text CHECK (queued|running|judging|complete|failed),
                   config_json jsonb, cost_usd numeric, baseline_run_id fk nullable)
conversations     (run_id fk, persona_id fk, status text, ended_reason text,
                   turn_count int, transcript_json jsonb)   -- canonical transcript
judgments         (conversation_id fk unique, result_json jsonb,
                   judge_model text, judge_prompt_version text, latency_ms int)
reports           (run_id fk unique, aggregate_json jsonb, generated_at timestamptz)
```

Invariants the coding agent must enforce:
- A transcript is **append-only**; never mutate after `conversations.status = complete`.
- `judgments.judge_prompt_version` is written on every judgment — reports must refuse to aggregate across different judge versions (raise, don't warn).
- `personas.seed` + `persona_sets.version` fully determine a persona **sample** (its dimension values) → the *sample* is reproducible. The resulting conversation and judgment are LLM-stochastic and are **not** run-level reproducible — do not write tests asserting deterministic outcomes.

---

## 6. Persona engine

### 6.1 Schema (`personas/schema.py`)

```python
class DimensionSpec(BaseModel):
    """A behavioral dimension as a distribution, not a fixed value."""
    name: Literal["price_sensitivity","urgency","brand_loyalty",
                  "tech_literacy","frustration"]
    dist: Literal["beta"]            # v1: Beta only
    alpha: float; beta: float        # e.g. price-sensitive SMB: Beta(8,2)

class PersonaSpec(BaseModel):        # defined in YAML library files
    label: str                       # "price_sensitive_smb_admin"
    segment: str                     # reporting segment key
    narrative: str                   # 2-3 sentence backstory template
    goal: str                        # e.g. "cancel subscription due to budget cuts"
    dimensions: list[DimensionSpec]
    behavioral_quirks: list[str]     # human: sampled subset (§6.3); ai_agent: all-on core rules
    monthly_value_usd: float         # for revenue-at-risk estimate
    weight: float = 1.0              # allocation weight across N conversations (§6.4)
    kind: Literal["human","ai_agent"] = "human"  # selects the base prompt + report split (ADR-0006)

class PersonaSample(BaseModel):      # concrete draw, stored per-persona row
    spec_label: str; segment: str; seed: int
    values: dict[str, float]         # dimension → sampled value in [0,1]
    quirks: list[str]
    rendered_goal: str
```

### 6.2 Distributional variance (core differentiator — do not shortcut)
`sampler.py` draws each dimension from its Beta distribution with a per-persona `seed`. **The same PersonaSpec must produce visibly different concrete personas across draws.** Unit test: sample 100 draws of one spec; assert stddev of each dimension > 0.05 and mean within 0.05 of the Beta mean.

### 6.3 Anti-cooperative rendering (`renderer.py`)
LLM-simulated customers are cooperative to a fault. The renderer MUST inject realism instructions scaled by sampled values, e.g.:
- frustration > 0.6 → "You interrupt with short, clipped replies. You do not thank the agent."
- tech_literacy < 0.3 → "You misunderstand one instruction per conversation and say so."
- urgency > 0.7 → "If the agent has not addressed your goal by turn 3, threaten to leave."
- Random quirk pool (typos, topic shifts, 'let me check with my manager', ignoring one question) — sample 1–2 per persona.

Quirks are declared in the YAML as stable KEYS; the renderer owns the wording in a `QUIRK_REGISTRY` (every key must have an entry — test-enforced). The persona prompt template lives in `renderer.py` as a versioned constant `PERSONA_PROMPT_V1`. A **human** persona must never reveal it is synthetic, never break character, and must **end the conversation** (output the literal token `[END_CONVERSATION]`) when its goal is resolved or it decides to give up — the runner keys off this token.

**Kind branch (ADR-0006).** `render_persona_prompt` branches on `PersonaSpec.kind`. `human` → `PERSONA_PROMPT_V1` (above). `ai_agent` → `AI_AGENT_PROMPT_V1`, a separate base template for a **delegated AI buyer-agent** (segment #7) that *openly discloses* it is an assistant acting on a principal's behalf — the inverse of the human "never reveal you are an AI" rule. For `ai_agent`: all quirks are on (not a 1–2 subset), the human affect trait-rules are not applied, and a tunable `mandate_ceiling(price_sensitivity, monthly_value_usd)` maps the sampled strictness to a concrete $/mo ceiling in the brief.

### 6.4 persona library (v1.1)
One YAML file: `subscription_ecom_cancellation_v1.yaml` (internal `version: v1.1`) with 7 specs.
Six **human** segments (kind: human): price_sensitive_smb_admin · angry_refund_demander ·
confused_first_time_buyer · loyal_but_billing_frustrated · comparison_shopping_power_user ·
passive_churner (says little, leaves quietly — hardest save). Plus one **prospective** segment:
`delegated_ai_buyer_agent` (kind: ai_agent, segment `ai_delegate`, ADR-0006) — a customer's own
AI assistant executing a cancellation mandate: polite, emotionally inert, programmatic, immune to
empathy/discount tactics. Marked prospective (design-level sources, not transcripts); do NOT cite
its results as calibrated. The library documents per-parameter priors + a CHANGELOG.

**Allocation.** The requirement is that **every segment clears the n≥20 small-sample guard**
(§9.1) at the demo N — never silently drop a segment to near-zero. The shipped library achieves
this with a **uniform split** (7 specs at N=250 → ~36 each), so `weight` is optional. Specs *may*
carry an explicit `weight` to skew the mix; the sampler honors weights deterministically given the
run seed (largest-remainder rounding, sums to exactly N). Note: the `ai_delegate` segment is
reported in its own row and never blended into human toplines (§9.1), so its inclusion does not
dilute the human headline.

---

## 7. Simulation runner

### 7.1 Conversation loop (`runner/graph.py`)
Two-node loop: `persona_turn → agent_turn → (loop | end)`. (Week-1 scaffold implements this as a plain async loop, not LangGraph — same node boundaries and termination rules; ADR-0005.)
Termination (`termination.py`), first match wins:
1. Persona emits `[END_CONVERSATION]`.
2. `turn_count >= max_turns` (config default 12) → `ended_reason = "max_turns"`.
3. Agent adapter error after retries → `ended_reason = "agent_error"` (conversation kept, flagged, excluded from rate metrics but counted in an `error_rate` metric).
4. Persona LLM refusal/failure → retry once with same seed context; then mark `persona_error`.

### 7.2 Adapters (`runner/adapters/`)
```python
class AgentAdapter(Protocol):
    async def send(self, conversation_id: str,
                   history: list[Turn]) -> AgentReply: ...
```
- `webhook.py`: POST `{conversation_id, messages:[{role,content}]}` → expects `{content: str}`. Timeout 30s, 2 retries w/ exponential backoff + jitter. Configurable headers for auth.
- `mock.py`: deterministic-ish fake SaaS retention agent (Haiku with a fixed retention-agent system prompt, temperature 0.3, its own versioned prompt constant). Used by `scripts/demo.sh`, integration tests, and as the "before" agent in the before/after demo (the "after" is the same mock with an improved instruction block — both prompt variants ship in the repo).

### 7.3 Orchestrator (`runner/orchestrator.py`)
- asyncio semaphore, default concurrency 20 (config).
- **Cost cap:** hard USD ceiling per run (config default $5). Telemetry tallies tokens per call; exceeding the cap cancels pending conversations, marks run `complete` with `partial=true` in `config_json`. **A full 250-conversation demo run needs a higher cap** — estimate expected cost (~$3–5 for 250 convos, dominated by 250 Sonnet judge calls on multi-turn transcripts; a before/after demo is two such runs) and set the cap for the demo via `demo.sh`/config, not the $5 default. A `partial=true` run MUST surface a prominent banner in the report UI (not just a JSON flag) — silent truncation shrinks segment n and misleads the reader.
- **Resumability:** on start, orchestrator queries DB for this run's incomplete conversations and only launches those. Crash-safe by construction; no in-memory-only state.
- Emits SSE events: `run_started, conversation_complete(n/total), judging_started, report_ready, run_failed`. The frontend must re-fetch run state from REST on SSE (re)connect — a multi-minute run will drop the stream; progress is reconstructed from the DB, never assumed lost.

---

## 8. Outcome judge

### 8.1 Contract (`judge/schema.py`) — the product's spine
```python
class JudgmentResult(BaseModel):
    conversion: bool                  # persona's goal outcome flipped to retained/converted
    churn_signal: float               # 0..1, calibration-free ordinal score
    escalation: bool                  # demanded human / supervisor
    csat_proxy: int                   # 1..5 (for kind=ai_agent, score the PRINCIPAL's likely
                                      # satisfaction with the outcome — mandate met = high; ADR-0006)
    task_completed: bool              # agent completed what it was asked (may coexist w/ churn)
    lost_at_turn: int | None          # turn index where outcome became unrecoverable
    failure_mode: str | None          # short business-language tag, e.g.
                                      # "repeated_discount_without_acknowledging_budget"
    rationale: str                    # 2-3 sentences, BUSINESS language, no eval-speak
```
Enforced via structured outputs (JSON schema). One judgment call per conversation; retries (2) on schema violation. **Judge runs at temperature 0.** Strip `[END_CONVERSATION]` and any control tokens from the transcript before it reaches the judge — control tokens must never leak into scoring or `rationale`.

> **Naming debt (ADR-0004, to write in wk2):** `conversion: bool` is overloaded for a
> cancellation/churn flow ("goal outcome flipped to retained/converted"). The planned refactor
> is a `goal_outcome` enum (`retained | churned | converted | escalated`) — cleaner for the
> judge prompt and the report. Not done in v1 to avoid a schema churn mid-sprint; write the ADR
> when the judge lands.

### 8.2 Rubric discipline
`docs/JUDGE_RUBRIC.md` is the human-readable source of truth; `judge/prompts.py` implements it and carries `JUDGE_PROMPT_VERSION = "v1"`. **Any rubric change bumps the version** — the report layer refuses cross-version aggregation (§5). Rubric must define each metric with 2 positive + 2 negative examples, and explicitly instruct: judge only from transcript evidence; when ambiguous, score conservatively (churn_signal toward 0.5, not extremes).

### 8.3 Consistency benchmark (`judge/consistency.py`) — week-2 check (not CI-blocking in v1, ADR-0003)
Harness: run the judge N=10 times on each golden transcript (§10; 6 in v1).
Target thresholds (reviewed manually in v1; nightly job logs failures, does not block PRs):
- Boolean fields (conversion, escalation, task_completed): ≥ 9/10 agreement per transcript.
- churn_signal: stddev ≤ 0.1 per transcript.
- lost_at_turn: mode agreement ≥ 8/10 (None counts as a value).
If thresholds fail → tighten rubric, do not loosen thresholds (ADR required to change thresholds).

---

## 9. Reports

### 9.1 Aggregation (`reports/aggregate.py`)
Per segment: n, conversion/churn-save rate, escalation rate, mean csat_proxy, error_rate, top-3 `failure_mode` tags with counts, drop-off histogram of `lost_at_turn`, and a revenue-at-risk figure. Compute `Σ(monthly_value_usd × churn_signal)` over non-converted conversations internally and retain the raw sum in `aggregate_json` (for the future backtest to calibrate), but in v1 **render it as a relative index** (worst vs. best segment), not absolute dollars — the absolute dollar figure is gated behind calibration (ADR-0002).
**Small-n guard:** any segment with n < 20 renders with a "low sample" badge and no revenue figure.
**AI-delegate split (ADR-0006):** segments with `kind=ai_agent` (e.g. `ai_delegate`) are reported in their own row and **never blended into the human-segment toplines** — this is what enables the demo line "saves X% of humans, Y% of AI-delegated cancellations." The human/AI split keys off `PersonaSpec.kind`.

### 9.2 Diff (`reports/diff.py`)
Given `run_id` + `baseline_run_id`: per-segment deltas on all rates with 95% CIs (two-proportion z-interval; if a stats dep is undesirable, implement Wilson intervals by hand — 20 lines). **Refuse to diff** runs with different persona_set versions or judge versions.

### 9.3 Frontend report page — this IS the product
One screen: headline (overall churn-save rate + worst-segment callout sentence, auto-generated), segment bar chart, drop-off turn chart, top failure modes with one representative transcript excerpt each (max 3 turns shown), revenue-at-risk card (rendered as a **relative index**, not dollars — ADR-0002). Compare view — **the demo centerpiece** — same layout with before/after delta arrows; the relative delta between two of our own runs is the defensible claim (ADR-0002). **No trace viewer. No raw JSON.** A VP of CX must parse it in 90 seconds. (Print stylesheet deferred, §3.1.)

---

## 10. Golden set & testing strategy

- **Golden transcripts** (`tests/golden/`): **6 in v1** (clean save, clean churn, escalation, task-complete-but-churned, persona gives up silently, discount-loop failure); expand to the full 12 post-sprint (adding: agent policy violation, ambiguous save, agent error mid-run, max-turns timeout, sarcastic customer, downgrade save). Each has a hand-labeled expected `JudgmentResult` (booleans + lost_at_turn exact; churn_signal ±0.2 tolerance).
- Unit tests: no network. Persona sampling statistics, renderer output contains scaled quirk instructions, termination rules, cost-cap math, diff math.
- Integration tests: full run of 10 conversations vs `mock.py` with a mocked persona LLM (canned scripts) → report generates; judge tested against golden set with live Sonnet in a nightly job, mocked in PR CI.
- CI (`ci.yml`): ruff + mypy + eslint + unit + integration(mocked). Nightly: golden judge accuracy + consistency benchmark; failure pings (log, not block).

---

## 11. Config, secrets, ops

- All config via env (`config.py`): `ANTHROPIC_API_KEY, DATABASE_URL, PERSONA_MODEL, JUDGE_MODEL, MAX_CONCURRENCY, RUN_COST_CAP_USD, MAX_TURNS, LOG_DIR`. Secrets load from a git-ignored `backend/.env` (template: `backend/.env.example`); a real exported env var overrides it.
- `telemetry.py`: structured JSON logs (run_id, conversation_id on every line), per-run token/cost tally persisted to `runs.cost_usd`. Any log line carrying a `run_id` is **also appended to a durable per-run file** `logs/run-<id>.jsonl` (`LOG_DIR`, git-ignored) — the audit trail beyond stdout.
- Results export: `python -m vantage.export <run_id>` writes `exports/run-<id>.{json,md,html}` — a structured dump, a Markdown transcript report, and a **browsable HTML run viewer** (per-segment ended-reason breakdown + collapsible transcripts) for human observation before the week-3 report exists. CI emits a JUnit XML test report. `logs/`, `exports/`, `test-results/` are git-ignored.
- No PII by design in v1 (synthetic conversations only). If a customer webhook returns real customer data, we do not store anything beyond the agent's reply text. Note this in ONBOARDING.md.
- Deploy target: single Docker compose (api + frontend static) — do not build k8s/terraform.

## 12. Ethics & safety guardrails (non-negotiable)
- Simulations run ONLY against endpoints the customer owns or has authorized in writing; `agents.instructions_note` must record authorization source. The public demo runs against our own `mock.py` — **never** point the runner at third-party production bots without explicit permission (rate/abuse/ToS risk).
- Rate limit outbound webhook calls to 2 rps per agent by default.
- Personas never impersonate real individuals; no real names/emails in generated content (renderer uses obviously synthetic placeholders like "Jordan R., Acme Freelancing").

## 13. Milestones (map to the 4-week plan; each has a demo)

| Week | Deliverable | Acceptance criteria |
|---|---|---|
| 1 | Persona engine + runner + mock agent | `scripts/demo.sh --n 20` completes vs mock agent; transcripts in DB; sampling stats test green; resumable after kill -9 |
| 2 | Judge + consistency harness + golden set | Golden accuracy: booleans ≥ 5/6 correct on the v1 golden set; consistency check run and reviewed (not CI-blocking, ADR-0003); rubric doc merged |
| 3 | Segment report + diff + frontend | Report page renders from a 250-conversation run; before/after compare works on the two mock-agent prompt variants; printable |
| 4 | Hardening + demo polish + docs | Full demo < 10 min cold-start on a fresh machine following README only, **run entirely against `mock.py`** (never a third-party production bot, §12); ONBOARDING.md is a best-effort quickstart; BACKTEST_PROTOCOL.md written |

## 14. Explicit non-goals / roadmap parking lot
Voice simulation (v3+), prosody-aware judging of historical call recordings (v2 — new judge input type, same report layer), judgment graph (v3), auth/multi-tenant, EU AI Act mapping, fine-tuning export, Intercom/Gorgias native integrations (webhook adapter only in v1).

**Agent-to-agent (optionality, not the plan):** as customers increasingly delegate account tasks to their own AI agents, the same simulator tests agent-to-agent performance — a synthetic buyer-agent is a persona spec (`kind: ai_agent`), not a new platform. A first prospective spec (`delegated_ai_buyer_agent`, segment #7) already ships in the v1.1 library (ADR-0006), and the report separates human vs. AI-delegated outcomes. This is expansion optionality the architecture genuinely supports; do NOT present any specific adoption-rate/timeline as a forecast.

## 15. Conventions for the coding agent
- Conventional commits; small PRs (one spec section ≈ one PR).
- Every module gets a docstring stating its spec section (e.g. "Implements §7.3").
- Deviation from this spec ⇒ write an ADR first, then implement.
- Prompts are code: versioned constants, changed only with version bumps + changelog line in the prompt file header.
- When uncertain between simplicity and generality, choose simplicity — this codebase's job is to survive 4 weeks and a YC demo, then earn the right to be generalized.
