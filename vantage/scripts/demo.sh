#!/usr/bin/env bash
# One command: seed -> run N sims vs the mock agent -> print summary (§3, §13 week 1).
# Usage: ./scripts/demo.sh [--n 20] [--variant before|after] [--cost-cap-usd 5]
#
# Requires: ANTHROPIC_API_KEY in the environment (or an `ant auth login` profile).
# DB defaults to local SQLite (ADR-0005); set DATABASE_URL to point at Supabase Postgres.
set -euo pipefail

cd "$(dirname "$0")/../backend"

# Create/refresh a virtualenv and install the package if needed.
if [ ! -d ".venv" ]; then
  echo "Creating virtualenv..."
  python3.12 -m venv .venv 2>/dev/null || python3 -m venv .venv
  ./.venv/bin/pip install -q --upgrade pip
  ./.venv/bin/pip install -q -e ".[dev]"
fi

if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "WARNING: ANTHROPIC_API_KEY is not set. The demo makes live LLM calls and will fail." >&2
  echo "Set it with:  export ANTHROPIC_API_KEY=sk-ant-..." >&2
fi

exec ./.venv/bin/python -m vantage.cli "$@"
