"""Central configuration. Implements §11 — all env vars are declared here, nowhere else.

Model strings are config, never hardcoded (§4). Temperatures are pinned per the spec review:
persona = 0.9 for behavioral variance, judge = omitted on Sonnet 5 (non-default sampling
params 400 on that model, so the judge relies on structured outputs + no thinking; week 2).
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Load secrets from backend/.env regardless of the current working directory. This file is
# gitignored — put your ANTHROPIC_API_KEY there (see backend/.env.example). A real exported
# environment variable still overrides the file.
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), env_prefix="", extra="ignore")

    # --- Secrets / connections -------------------------------------------------
    anthropic_api_key: str = ""  # read by the Anthropic SDK from env too; declared for clarity
    # Default to a zero-setup local SQLite DB (ADR-0005). Point at Supabase Postgres in prod:
    #   postgresql+asyncpg://USER:PASS@HOST:5432/postgres
    database_url: str = "sqlite+aiosqlite:///./vantage.db"

    # --- Models (§4) -----------------------------------------------------------
    persona_model: str = "claude-haiku-4-5"
    judge_model: str = "claude-sonnet-5"  # used in week 2

    # --- Sampling / behavior ---------------------------------------------------
    persona_temperature: float = 0.9  # non-trivial variance; Haiku 4.5 accepts temperature
    mock_agent_temperature: float = 0.3  # deterministic-ish mock retention agent (§7.2)

    # --- Runner (§7.3) ---------------------------------------------------------
    max_concurrency: int = 20
    run_cost_cap_usd: float = 5.0  # demo runs override this higher via demo.sh (§7.3)
    max_turns: int = 12
    webhook_rps: float = 2.0  # outbound rate limit per agent (§12)

    # Durable per-run JSONL logs are written here (CWD-relative, like the DB). Gitignored.
    log_dir: str = "logs"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


settings = Settings()
