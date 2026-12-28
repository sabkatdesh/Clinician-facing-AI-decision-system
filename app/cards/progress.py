"""Where each card is, so that the drafter and the validator can work at the same time and a stop loses nothing."""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_ROUNDS = 2  # corrections before a person has to look
EVENTS = ("draft_started", "drafted", "validation_started", "passed", "failed")


@dataclass
class State:
    status: str = "todo"  # todo | drafting | drafted | validating | needs_fix | ai_checked | needs_owner
    rounds: int = 0  # failed checks so far


@dataclass(frozen=True)
class Job:
    kind: str  # draft | fix | validate
    slug: str


class Progress:
    def __init__(self, path: Path):
        self.path = path
        saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.states = {slug: State(**value) for slug, value in saved.items()}

    def state(self, slug: str) -> State:
        return self.states.get(slug, State())

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.path.with_suffix(".tmp")
        partial.write_text(json.dumps({k: asdict(v) for k, v in self.states.items()}, indent=1), encoding="utf-8")
        os.replace(partial, self.path)

    def record(self, slug: str, event: str) -> None:
        if event not in EVENTS:
            raise ValueError(f"unknown event {event!r}; use one of {EVENTS}")
        state = self.states.setdefault(slug, State())
        if event == "failed":
            state.rounds += 1
            state.status = "needs_owner" if state.rounds > MAX_ROUNDS else "needs_fix"
        else:
            state.status = {
                "draft_started": "drafting", "drafted": "drafted",
                "validation_started": "validating", "passed": "ai_checked",
            }[event]  # fmt: skip
        self._save()

    def reset_running(self) -> None:
        """After a stopped session nothing is running: give those cards back."""
        for state in self.states.values():
            if state.status == "drafting":
                state.status = "needs_fix" if state.rounds else "todo"
            elif state.status == "validating":
                state.status = "drafted"
        self._save()

    def next_step(self, order: Sequence[str], drafters: int = 1, validators: int = 1) -> list[Job]:
        """Jobs that can start now, given the agents that are free."""
        status = {slug: self.state(slug).status for slug in order}
        free_validators = validators - sum(s == "validating" for s in status.values())
        free_drafters = drafters - sum(s == "drafting" for s in status.values())
        jobs = [Job("validate", x) for x, s in status.items() if s == "drafted"][: max(free_validators, 0)]
        fixes = [Job("fix", x) for x, s in status.items() if s == "needs_fix"]
        fresh = [Job("draft", x) for x, s in status.items() if s == "todo"]
        return jobs + (fixes + fresh)[: max(free_drafters, 0)]
