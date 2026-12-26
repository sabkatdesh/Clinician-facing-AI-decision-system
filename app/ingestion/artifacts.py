"""Finished steps on disk, so a crashed run continues where it stopped. The folder is git-ignored."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

DATA_ROOT = Path(__file__).resolve().parents[2] / "data" / "ingestion"


def file_hash(path: Path) -> str:
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


class ArtifactStore:
    def __init__(self, root: Path):
        self.root = root

    def path(self, stage: str, key: str) -> Path:
        return self.root / stage / f"{key}.json"

    def get(self, stage: str, key: str) -> Any | None:
        path = self.path(stage, key)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def put(self, stage: str, key: str, value: Any) -> Path:
        """Atomic: a reader sees the whole file or none."""
        path = self.path(stage, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(f".{os.getpid()}.tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        os.replace(temporary, path)
        return path
