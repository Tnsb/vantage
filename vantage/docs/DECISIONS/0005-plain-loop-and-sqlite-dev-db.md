# ADR-0005: Plain-asyncio conversation loop (not LangGraph) and SQLite dev DB for the week-1 scaffold

**Status:** Accepted (MVP v0.1, week 1)

## Context
The spec (§4, §7.1) pins **LangGraph** for the conversation loop and **Supabase Postgres**
for storage. Two realities of the week-1 build sprint push against taking both literally on
day one:

1. The conversation loop the spec actually describes is a **2-node state machine**
   (`persona_turn → agent_turn → (loop | end)`) with the explicit instruction "keep LangGraph
   usage thin — a simple 2-node loop; do not build abstractions on it" (§4). That is a `while`
   loop with a termination check. LangGraph adds a dependency tree (langchain-core, etc.) and
   a programming model that earns its keep only once the graph is non-trivial.
2. Requiring a running Postgres to execute `scripts/demo.sh --n 20` raises the bar for a fresh
   machine following the README — which is exactly the week-4 acceptance criterion (§13). A
   zero-setup default lets the loop, persistence, and resume logic be exercised immediately.

## Decision
For the **week-1 scaffold only**:
- Implement the conversation loop as a **plain `async` loop** in `runner/graph.py` (same file
  path and node boundaries the spec names), with termination handled by `runner/termination.py`
  exactly as specified (§7.1). No LangGraph dependency yet.
- Make `DATABASE_URL` fully configurable and **default to `sqlite+aiosqlite`** for local dev.
  The data model uses portable SQLAlchemy types and Python-generated UUIDs so the same models
  run on SQLite and on Supabase Postgres unchanged. `db/schema.sql` remains the **Postgres
  canonical** reference (per §3.1).

## Alternatives considered
- **Adopt LangGraph now, exactly as specced.** Rejected for week 1: cost (deps, complexity)
  with no benefit at a 2-node loop; revisit if/when the graph gains branches, retries as nodes,
  or sub-graphs.
- **Require Postgres for the demo from day one.** Rejected: raises cold-start friction against
  the week-4 "<10 min on a fresh machine" bar; Postgres stays the production target and the
  demo can point at Supabase by setting `DATABASE_URL`.

## Consequences
- `runner/graph.py` is a thin loop; if the state machine grows branches, re-evaluate LangGraph
  and write a follow-up ADR before adding it.
- Crash-safe resume (§7.3) is implemented at the DB/orchestrator layer, independent of the loop
  library, so this decision does not affect resumability.
- The demo runs on SQLite by default; pointing `DATABASE_URL` at Supabase Postgres is a
  one-line env change with no code change.
