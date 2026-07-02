# Vantage — Progress Checklist

Living status of the 4-week MVP build. Updated as we work. Maps to the milestones in
`docs/VANTAGE_SPEC.md` §13. Legend: ✅ done · 🟡 in progress · ⬜ not started.

_Last updated: 2026-07-01_

---

## Planning & docs (pre-build)
- ✅ Reviewed investor brief and project goals (`docs/Vantage_Investor_Brief_v2.pdf`)
- ✅ Reviewed technical spec (`docs/VANTAGE_SPEC.md`)
- ✅ Spec-review pass: demo-integrity fixes + scope cuts (`docs/VANTAGE_SPEC_CHANGES.md`)
- ✅ ADR-0002 — relative deltas over absolute revenue
- ✅ ADR-0003 — consistency benchmark as manual check, not CI gate
- ✅ ADR-0005 — plain async loop (not LangGraph) + SQLite dev DB; spec §4/§7.1 cross-referenced
- ✅ ADR-0006 — delegated AI buyer-agent persona (segment #7) + `kind: human|ai_agent`
  discriminator; strategic optionality for the "customers delegate to their own AI agents" thesis
- ✅ All ADRs consolidated under `vantage/docs/DECISIONS/`; SPEC + SPEC_CHANGES reconciled
- ✅ Architecture docs reconciled (`docs/vantage_architecture.html`,
  `docs/vantage_architecture_components.html`): consistency as reviewed check not CI gate,
  revenue-at-risk as relative index (ADR-0002/0003); **+ segment #7** — delegated AI buyer-agent
  in the persona prose, human/AI report split ("saves X% of humans, Y% of AI-delegated"), and the
  agent-to-agent expansion narrative (level-1, framed as optionality). Note: both still list
  LangGraph + Supabase as target-state stack (per ADR-0005 the week-1 build uses plain loop + SQLite)
- ✅ `PROJECT_SUMMARY.md` — one-page overview
- ✅ `docs/vantage_week1_workflow.html` — plain-language **end-to-end** walkthrough of week 1
  (7-step pipeline, persona sampling, conversation loop, reliability, **how it's tested** —
  test-pyramid + what each layer proves, what's stored, and run-it incl. the `.env` key step)
- ✅ `docs/Vantage_Investor_Brief_v3.md` — updated brief (supersedes v2 PDF): week-1 build status,
  agent-to-agent expansion (segment #7), relative-delta discipline, corrected the "real public
  agents" overclaim → controlled/authorized-only agents (matches §12)
- ⬜ Fill in the v3 brief's TEAM section (weighted heavily by YC — still a placeholder)
- ⬜ Regenerate the brief PDF from `Vantage_Investor_Brief_v3.md` for submission (optional)

## Week 1 — Persona engine + runner + mock agent
**Acceptance (§13): `demo.sh --n 20` completes vs mock agent; transcripts in DB; sampling
stats test green; resumable after kill -9.**

- ✅ Repo scaffold (monorepo layout, pyproject, config, telemetry, LLM wrapper)
- ✅ ADR-0005 — plain-asyncio loop (not LangGraph) + SQLite dev DB for week 1
- ✅ Persona schema (§6.1) — dimensions as Beta distributions
- ✅ Distributional sampler (§6.2) — variance test green (stddev > 0.05, mean within 0.05)
- ✅ Anti-cooperative renderer (§6.3) — realism instructions scaled by sampled values
- ✅ persona library YAML → **v1.1** (§6.4) — adopted the rigorous library (documented priors +
  per-parameter rationale, CHANGELOG, quirk-registry design); quirk KEYS resolved via
  `QUIRK_REGISTRY` in renderer.py, registry-completeness invariant test-enforced. Uniform
  allocation clears n≥20 at N=250 (weights optional)
- ✅ Segment #7 `delegated_ai_buyer_agent` (kind: ai_agent, ADR-0006) — separate `AI_AGENT_PROMPT_V1`
  base template, all-on quirks, `mandate_ceiling()` mapping (price_sensitivity→$/mo); human
  segments 1–6 unchanged. Renders correctly (verified). Root addition file merged + deleted
- ✅ Conversation loop (§7.1) — persona↔agent, termination rules, control-token stripping
- ✅ Adapters (§7.2) — `webhook` (primary) + `mock` retention agent w/ before+after variants
- ✅ Orchestrator (§7.3) — asyncio fan-out, cost cap → partial, crash-safe DB resume, SSE events
- ✅ Data model + repo (§5) — SQLAlchemy models mirror spec; append-only transcript guard
- ✅ `db/schema.sql` — Postgres canonical
- ✅ Minimal API — health, POST /runs, GET /runs/{id}
- ✅ `scripts/demo.sh` + `vantage.cli` demo runner
- ✅ Unit tests (network-free): sampling stats, renderer, termination, cost-cap math
- ✅ Integration + regression tests: full run, resume, error-handling, role-mapping guards,
  per-run logging + export w/ mocked LLM (32 tests green)
- ✅ Results logging & export: per-run JSONL audit trail (`logs/run-<id>.jsonl`),
  `python -m vantage.export <run_id>` → JSON + Markdown + **browsable HTML run viewer**
  (per-segment ended-reason breakdown + collapsible transcripts, light/dark), and JUnit XML in CI
  (all git-ignored). Verified on the real live run
- ✅ Crash-safe resume — test-proven: after a simulated partial run, re-execute runs ONLY the
  incomplete conversations and never mutates completed transcripts (§7.3)
- ✅ **Live end-to-end demo run** against real Claude Haiku — `--n 20` → 20/20 complete, $0.15,
  realistic ending mix (14 natural end, 6 max-turns); transcripts read as genuine customer
  conversations (e.g. price-sensitive admin holds a $30 ceiling, rejects the discount)
- ✅ **Bug found + fixed via the live run:** the persona↔LLM role mapping was inverted (persona
  cued as the agent → empty turns → API 400s). Fixed to persona=assistant / agent=user + leading
  primer; added error logging + empty-content guards + 2 regression tests
- ⬜ CI green on GitHub — optional publish step (workflow written; repo not yet init'd/pushed)
- ⬜ (optional) `kill -9` a live run mid-flight to visually confirm resume (mechanism test-proven)

## Week 2 — Judge + consistency harness + golden set
**Acceptance (§13, revised): booleans ≥ 5/6 correct on v1 golden set; consistency reviewed
(not CI-blocking, ADR-0003); rubric doc merged.**

- ⬜ `judge/schema.py` — JudgmentResult contract (§8.1); note `goal_outcome` enum ADR-0004
- ⬜ `docs/JUDGE_RUBRIC.md` — human-readable source of truth (§8.2)
- ⬜ `judge/prompts.py` — implements rubric, `JUDGE_PROMPT_VERSION` (mirror rubric doc)
- ⬜ `judge/judge.py` — Sonnet 5 call, structured outputs, retries; strip control tokens; omit temperature (Sonnet 5 rejects non-default sampling)
- ⬜ Wire judge into run lifecycle (`status='judging'`), persist `judgments`
- ⬜ 6 golden transcripts + hand-labeled expected results (§10); **+1 for segment #7**
  (mandate-met save + mandate-failed cancellation) → golden set grows toward 7 (ADR-0006)
- ⬜ Judge `csat_proxy` for `ai_delegate`: score as the **principal's** satisfaction (mandate
  met = high) and say so in the rationale (ADR-0006)
- ⬜ `judge/consistency.py` — N=10 benchmark script (manual, not blocking)
- ⬜ Report layer refuses cross-judge-version aggregation (§5)

## Week 3 — Segment report + diff + frontend
**Acceptance (§13): report renders from a 250-conversation run; before/after compare works;
printable dropped (§3.1).**

- ⬜ `reports/aggregate.py` — per-segment rollups, drop-off histogram, revenue-at-risk (relative index, ADR-0002), n<20 small-sample guard
- ⬜ Report `ai_delegate` in its **own row**, never blended into human toplines; human/AI split
  keys off `PersonaSpec.kind` → enables the "saves X% of humans, Y% of AI delegates" line (ADR-0006)
- ⬜ `reports/diff.py` — per-segment deltas + Wilson CIs; refuse cross-version diffs
- ⬜ Frontend scaffold (React + Vite + TS + Tailwind + recharts)
- ⬜ Report page (§9.3) — headline, segment chart, drop-off chart, failure modes, revenue card
- ⬜ Compare view — before/after delta arrows (demo centerpiece)
- ⬜ SSE run-progress stream + frontend reconnect (§7.3)
- ⬜ Engineer before/after mock variants to produce an above-noise delta on a target segment

## Week 4 — Hardening + demo polish + docs
**Acceptance (§13): full demo < 10 min cold-start on a fresh machine, entirely against `mock.py`.**

- ⬜ Docker compose (api + frontend static) — single-command deploy (§11)
- ⬜ Cold-start README verification on a fresh machine
- ⬜ `docs/BACKTEST_PROTOCOL.md` (§13)
- ⬜ `docs/ARCHITECTURE.md` — prose + sequence diagrams
- ⬜ Demo hardening + YC application recording

## Known open items / decisions pending
- ⬜ `conversation` → `goal_outcome` enum refactor (ADR-0004 to write in wk2, §8.1)
- ⬜ Decide LangGraph adoption if the conversation loop gains branches (revisit ADR-0005)
- ⬜ Move from SQLite dev DB to Supabase Postgres for shared/staging use
