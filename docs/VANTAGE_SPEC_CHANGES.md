# VANTAGE_SPEC — Changes & Rationale

Record of the targeted edits made to `VANTAGE_SPEC.md` (MVP v0.1) during the review pass.
Goal of the pass: protect **demo integrity**, pin knobs the coding agent would otherwise
guess, and cut scope to a realistic 4-week solo sprint — without touching the decisions that
give the product its credibility.

Two ADRs back the decisions that change documented choices (all ADRs live in the repo at
`vantage/docs/DECISIONS/`):
- `vantage/docs/DECISIONS/0002-relative-deltas-over-absolute-revenue.md`
- `vantage/docs/DECISIONS/0003-consistency-check-not-ci-gate-v1.md`

---

## 1. Demo-integrity changes (the numbers must be defensible)

### Relative deltas over absolute revenue dollars — §9.1, §9.3 (ADR-0002)
- **Change:** Report is framed around before/after deltas and a **relative** revenue-at-risk
  index. Absolute dollar figures are gated behind calibration. The raw
  `Σ(monthly_value_usd × churn_signal)` is still computed and retained in `aggregate_json`.
- **Why:** All on-screen numbers are uncalibrated until the post-application backtest (§14).
  An absolute dollar figure invites "how do you know that's true?" — unanswerable
  pre-calibration. A delta between two runs of our *own* system is defensible because the
  shared persona bias largely cancels. Un-gating dollars later needs no data-model change.

### Cost cap vs. the 250-conversation demo — §7.3
- **Change:** Documented expected cost (~$3–5 per 250-run, dominated by 250 Sonnet judge
  calls; a before/after demo is two runs). Demo sets a higher cap explicitly via
  `demo.sh`/config rather than the $5 default. `partial=true` runs MUST show a prominent UI
  banner, not just a JSON flag.
- **Why:** The $5 default collides with the demo's required 250-persona run; a silent
  `partial` truncation shrinks segment n and misleads the reader on demo day.

### Persona allocation weights — §6.4
- **Change:** The persona-set YAML carries an explicit `weight` per spec controlling how N
  conversations apportion across specs. Default weights chosen so every spec — including
  `passive_churner` — clears n ≥ 20 at N=250. No silent uniform split.
- **Why:** Allocation was unspecified; it directly determines per-segment n and which
  segments clear the n≥20 small-sample guard (§9.1). The hardest-to-save segment is exactly
  the one that must not be hidden behind a "low sample" badge.

---

## 2. Correctness / clarity the agent would otherwise guess

### Judge & persona temperature — §4, §8.1
- **Change:** Pinned judge temp = 0, persona temp = 0.9 (config).
- **Why:** §8.3 demands ≥9/10 judge agreement but never pinned temperature; persona variance
  needs a non-trivial temperature. Left unstated, these get guessed inconsistently.

### Strip control tokens before judging — §8.1
- **Change:** `[END_CONVERSATION]` and any control tokens are stripped from the transcript
  before it reaches the judge.
- **Why:** Control tokens must never leak into scoring or `rationale`.

### `conversion` naming debt noted, not renamed — §8.1
- **Change:** Added a note flagging `conversion: bool` as overloaded for a churn/cancellation
  flow; planned refactor to a `goal_outcome` enum (`retained | churned | converted |
  escalated`) recorded as **ADR-0004 to write in wk2**. Not done in v1.
- **Why:** It's the right design but a schema churn mid-sprint; defer to when the judge lands.

### Reproducibility invariant reworded — §5
- **Change:** Only the persona **sample** (dimension values) is reproducible from
  seed + version; the conversation and judgment are LLM-stochastic and are NOT run-level
  reproducible. Explicit "do not write tests asserting deterministic outcomes."
- **Why:** Original wording ("any run is reproducible") overclaimed and would invite a
  false determinism test.

### SSE reconnection — §7.3
- **Change:** Frontend re-fetches run state from REST on SSE (re)connect; progress is
  reconstructed from the DB.
- **Why:** A multi-minute run will drop the stream; state must never be assumed lost.

---

## 3. Scope cuts for a realistic 4-week solo sprint — new §3.1

**Deferred in v1 (still on the roadmap):**
- DB migrations → single re-appliable `db/schema.sql` (alembic deferred); zero prod data exists.
- Golden set 12 → **6**; consistency benchmark as a manual script, not a CI-blocking gate
  (ADR-0003).
- Typed client generation → hand-write `api/client.ts`; skip OpenAPI codegen.
- ADR-for-every-decision / outsider-verified ONBOARDING → ADRs only for spec-changing
  decisions; ONBOARDING is best-effort.
- Printable report CSS → deferred; on-screen one-pager + Compare view are the demo.

**Explicitly NOT cut (moat / credibility):**
- Anti-cooperative persona rendering (§6.3)
- Distributional-variance test (§6.2)
- Judge rubric discipline (§8.2)

**Downstream acceptance-criteria updates:**
- §8.3 — retitled to a week-2 *check* (not gate); N runs over 6 golden transcripts; nightly
  logs failures, does not block PRs. Thresholds remain targets; "tighten the rubric, don't
  loosen thresholds" still holds.
- §10 — golden set is 6 in v1 (clean save, clean churn, escalation, task-complete-but-churned,
  persona gives up silently, discount-loop failure); full 12 post-sprint.
- §13 — Week 2: booleans ≥ 5/6 correct; consistency reviewed not blocking. Week 4: full demo
  runs **entirely against `mock.py`**, never a third-party production bot (§12); ONBOARDING is
  best-effort.

---

## 4. Open item — NOT a spec change (founder decision)

The **investor brief** still promises *"real numbers against actual public support agents of
real subscription e-commerce companies."* This contradicts §12's ethics guardrail (simulate
only against endpoints you own or are authorized to test). The spec is now internally
consistent — the demo runs against `mock.py` only. The brief line should be softened (e.g.
"against a realistic, controlled support agent") before submission. Not yet edited.

---

## 5. Build-time deviation (recorded during the week-1 scaffold)

Discovered while implementing, not part of the review pass — recorded here so the spec text
and the codebase stay reconciled (§15 requires an ADR before any deviation).

### Plain async loop + SQLite dev DB — §4, §7.1 (ADR-0005)
- **Change:** the 2-node conversation loop ships as a **plain async loop** (LangGraph deferred);
  `DATABASE_URL` **defaults to local SQLite** for zero-setup dev/demo (Supabase Postgres stays
  the prod target, one env-var away). Spec §4 (Orchestration + DB rows) and §7.1 now carry a
  pointer to ADR-0005.
- **Why:** at a genuine 2-node loop, LangGraph is dependency + complexity with no benefit
  ("choose simplicity", §15); requiring Postgres to run `demo.sh` raises cold-start friction
  against the week-4 "<10 min on a fresh machine" bar. Neither affects resumability (owned at
  the DB/orchestrator layer) and both revert cleanly if the loop grows branches / we move to
  shared Postgres.

---

## Files touched
_(paths are project-root-relative; the spec docs now live under `docs/`.)_
- `docs/VANTAGE_SPEC.md` — §3.1 (new), §4, §5, §6.4, §7.1, §7.3, §8.1, §8.3, §9.1, §9.3, §10, §13
- `vantage/docs/DECISIONS/0001-chat-only-scope.md` (foundational)
- `vantage/docs/DECISIONS/0002-relative-deltas-over-absolute-revenue.md` (new)
- `vantage/docs/DECISIONS/0003-consistency-check-not-ci-gate-v1.md` (new)
- `vantage/docs/DECISIONS/0005-plain-loop-and-sqlite-dev-db.md` (new, build-time deviation)
