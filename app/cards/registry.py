"""The list of diseases that get a card. `batch` 0 is the two pilots."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_PATH = Path(__file__).with_name("diseases.yaml")


class Disease(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    name_bn: str | None = None
    synonyms: list[str] = []
    group: str
    batch: int = Field(ge=0)
    icd11_code: str | None = None
    extra_pages: dict[str, list[str]] = {}  # source slug -> page labels the name search misses


def load_registry(path: Path = DEFAULT_PATH) -> list[Disease]:
    diseases = [Disease.model_validate(row) for row in yaml.safe_load(path.read_text(encoding="utf-8"))]
    for key in ("slug", "name"):
        values = [getattr(d, key).lower() for d in diseases]
        if repeated := {v for v in values if values.count(v) > 1}:
            raise ValueError(f"repeated {key}: {sorted(repeated)}")
    return diseases
