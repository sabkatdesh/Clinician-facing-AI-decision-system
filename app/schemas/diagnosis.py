"""What the model returns for the card-grounded differential (M06a). Ids only: no free clinical text but names."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Link(BaseModel):
    finding_id: str
    claim_id: str
    relation: Literal["supports", "against"]


class RankedDisease(BaseModel):
    slug: str
    links: list[Link] = []
    missing: list[str] = []  # claim ids no finding answers yet


class OutsideName(BaseModel):
    name: str
    finding_ids: list[str] = []


class DifferentialReply(BaseModel):
    ranked: list[RankedDisease] = []
    outside_kb: list[OutsideName] = []
    none_fits: bool = False
