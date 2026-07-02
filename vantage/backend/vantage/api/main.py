"""FastAPI app factory. Implements the API surface of §2/§7.3 (week-1 subset).

Week 1 exposes: health, launch a run, get run status. The one-page report endpoints and SSE
progress fill in across weeks 2-3; the SSE event contract is defined here so the frontend can
build against it.
"""
from __future__ import annotations

from fastapi import FastAPI

from ..db.session import init_db
from .routes import health, runs


def create_app() -> FastAPI:
    app = FastAPI(title="Vantage", version="0.1.0")

    @app.on_event("startup")
    async def _startup() -> None:
        await init_db()

    app.include_router(health.router)
    app.include_router(runs.router)
    return app


app = create_app()
