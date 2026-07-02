-- Postgres canonical schema (§5). This is the source of truth for the production Supabase DB.
-- Local dev creates tables from the SQLAlchemy models instead (ADR-0005); keep this in sync.
--
-- Invariants (enforced in application code, see db/repo.py):
--   * conversations.transcript_json is append-only; never mutated after status='complete'
--   * judgments.judge_prompt_version written on every judgment; reports refuse to aggregate
--     across different judge versions
--   * personas.seed + persona_sets.version fully determine a persona sample

CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- for gen_random_uuid()

CREATE TABLE agents (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at        timestamptz NOT NULL DEFAULT now(),
    name              text NOT NULL,
    adapter           text NOT NULL,             -- 'webhook' | 'mock'
    endpoint_url      text,
    headers_json      jsonb NOT NULL DEFAULT '{}',
    instructions_note text                        -- records authorization source (§12)
);

CREATE TABLE persona_sets (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at  timestamptz NOT NULL DEFAULT now(),
    name        text NOT NULL,
    version     text NOT NULL,
    yaml_source text NOT NULL,
    dims_json   jsonb NOT NULL DEFAULT '{}'
);

CREATE TABLE personas (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at     timestamptz NOT NULL DEFAULT now(),
    persona_set_id uuid NOT NULL REFERENCES persona_sets(id),
    label          text NOT NULL,
    sample_json    jsonb NOT NULL,               -- one row per SAMPLED persona (concrete values)
    seed           integer NOT NULL
);

CREATE TABLE runs (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at      timestamptz NOT NULL DEFAULT now(),
    agent_id        uuid NOT NULL REFERENCES agents(id),
    persona_set_id  uuid NOT NULL REFERENCES persona_sets(id),
    n_conversations integer NOT NULL,
    status          text NOT NULL DEFAULT 'queued'
                    CHECK (status IN ('queued','running','judging','complete','failed')),
    config_json     jsonb NOT NULL DEFAULT '{}', -- holds partial=true if cost-capped (§7.3)
    cost_usd        numeric NOT NULL DEFAULT 0,
    baseline_run_id uuid REFERENCES runs(id)
);

CREATE TABLE conversations (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at      timestamptz NOT NULL DEFAULT now(),
    run_id          uuid NOT NULL REFERENCES runs(id),
    persona_id      uuid NOT NULL REFERENCES personas(id),
    status          text NOT NULL DEFAULT 'queued',
    ended_reason    text,
    turn_count      integer NOT NULL DEFAULT 0,
    transcript_json jsonb NOT NULL DEFAULT '[]'  -- canonical transcript; append-only
);

CREATE TABLE judgments (
    id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at           timestamptz NOT NULL DEFAULT now(),
    conversation_id      uuid NOT NULL UNIQUE REFERENCES conversations(id),
    result_json          jsonb NOT NULL,
    judge_model          text NOT NULL,
    judge_prompt_version text NOT NULL,
    latency_ms           integer NOT NULL DEFAULT 0
);

CREATE TABLE reports (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at     timestamptz NOT NULL DEFAULT now(),
    run_id         uuid NOT NULL UNIQUE REFERENCES runs(id),
    aggregate_json jsonb NOT NULL,
    generated_at   timestamptz NOT NULL DEFAULT now()
);
