"""A hard spending limit for paid steps. The ledger is a local file, so the limit holds across restarts."""

from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path

# USD per 1M tokens (input, output), AWS price list, 2026-12-27.
PRICES = {
    "us.anthropic.claude-sonnet-4-6": (3.30, 16.50),
    "us.amazon.nova-2-lite-v1:0": (0.33, 2.75),
    "openai.gpt-oss-120b-1:0": (0.15, 0.60),
    "amazon.titan-embed-text-v2:0": (0.02, 0.0),
    "us.cohere.embed-v4:0": (0.12, 0.0),
}


class BudgetExceeded(Exception):
    pass


def cost(model: str, tokens_in: int, tokens_out: int) -> float:
    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1e6


class CostMeter:
    """Reserve the highest possible cost, call, then record the real one. The last ledger row of an id counts."""

    def __init__(self, ledger: Path, cap_usd: float):
        self.ledger, self.cap = ledger, cap_usd
        self._lock = threading.Lock()
        self._rows: dict[str, dict] = {}
        if ledger.exists():
            for line in ledger.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self._rows[row["id"]] = row

    def spent(self) -> float:
        return sum(row["usd"] for row in self._rows.values())

    def _write(self, ticket: str, model: str, tokens_in: int, tokens_out: int) -> None:
        usd = cost(model, tokens_in, tokens_out)
        row = {"id": ticket, "model": model, "in": tokens_in, "out": tokens_out, "usd": usd, "ts": time.time()}
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        with open(self.ledger, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
        self._rows[ticket] = row

    def reserve(self, model: str, est_in: int, max_out: int) -> str:
        with self._lock:
            total = self.spent() + cost(model, est_in, max_out)
            if total > self.cap:
                raise BudgetExceeded(f"the next call could bring the total to {total:.3f} of {self.cap:.2f} USD")
            ticket = uuid.uuid4().hex
            self._write(ticket, model, est_in, max_out)
            return ticket

    def record(self, ticket: str, tokens_in: int, tokens_out: int) -> None:
        with self._lock:
            self._write(ticket, self._rows[ticket]["model"], tokens_in, tokens_out)

    def cancel(self, ticket: str) -> None:
        """Only for a call the service refused: anything else may have been billed."""
        self.record(ticket, 0, 0)

    def by_model(self) -> dict[str, dict]:
        totals: dict[str, dict] = {}
        for row in self._rows.values():
            total = totals.setdefault(row["model"], {"calls": 0, "in": 0, "out": 0, "usd": 0.0})
            total["calls"] += 1
            for key in ("in", "out", "usd"):
                total[key] += row[key]
        return totals
