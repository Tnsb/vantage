"""Token/cost accounting + structured logging. Implements §11.

The pricing table is used ONLY to enforce the per-run USD cost cap (§7.3). These are
approximate standard rates (USD per 1M tokens) for the safety cap, not billing figures.
Keep in sync with the current model pricing.
"""
from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

from .config import settings

# (input $/1M, output $/1M) — standard rates, matched by model-string prefix.
PRICING: dict[str, tuple[float, float]] = {
    "claude-haiku-4-5": (1.0, 5.0),
    "claude-sonnet-5": (3.0, 15.0),
    "claude-opus-4-8": (5.0, 25.0),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    for prefix, (in_rate, out_rate) in PRICING.items():
        if model.startswith(prefix):
            return input_tokens / 1e6 * in_rate + output_tokens / 1e6 * out_rate
    # Unknown model: assume Sonnet-tier so the cap errs conservative (stops sooner).
    return input_tokens / 1e6 * 3.0 + output_tokens / 1e6 * 15.0


class CostTracker:
    """Per-run token/cost tally with a hard cap. Async-safe (§7.3)."""

    def __init__(self, cap_usd: float) -> None:
        self.cap_usd = cap_usd
        self.input_tokens = 0
        self.output_tokens = 0
        self.usd = 0.0
        self._lock = asyncio.Lock()

    async def add(self, model: str, input_tokens: int, output_tokens: int) -> None:
        async with self._lock:
            self.input_tokens += input_tokens
            self.output_tokens += output_tokens
            self.usd += cost_usd(model, input_tokens, output_tokens)

    @property
    def over_cap(self) -> bool:
        return self.usd >= self.cap_usd


_logger = logging.getLogger("vantage")


def _configure() -> logging.Logger:
    if not _logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        _logger.addHandler(handler)
        _logger.setLevel(logging.INFO)
    return _logger


def run_log_path(run_id: str) -> Path:
    """Path of the durable per-run JSONL log (`<log_dir>/run-<run_id>.jsonl`)."""
    return Path(settings.log_dir) / f"run-{run_id}.jsonl"


def log(event: str, **fields: object) -> None:
    """Structured JSON log line. run_id / conversation_id should be passed on every line (§11).

    Always emitted to stdout; when a `run_id` field is present, the same line is also appended to
    a durable per-run file so every run leaves an audit trail (see reports/exports use it).
    """
    line = json.dumps({"event": event, **fields}, default=str)
    _configure().info(line)
    run_id = fields.get("run_id")
    if run_id:
        try:
            path = run_log_path(str(run_id))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a") as fh:
                fh.write(line + "\n")
        except OSError:
            pass  # a logging failure must never break a run
