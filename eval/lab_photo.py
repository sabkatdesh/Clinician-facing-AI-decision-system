"""Lab-photo reading on 10 synthetic reports (M07b, B11). Paid Bedrock calls, under 0.05 USD.

The reports are drawn from eval/datasets/lab_photo/reports.json: invented values, invented names. They are printed
pages rendered to images (some tilted or low resolution), so this is an easier test than a phone photo.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).parent
DATASET = HERE / "datasets" / "lab_photo" / "reports.json"


def draw(report: dict) -> bytes:
    import pymupdf

    with pymupdf.open() as document:
        page = document.new_page(width=420, height=560)
        y = 40
        for line in ["SYNTHETIC DIAGNOSTIC CENTRE", "Patient: Test Child   ID: 000000", "", *report["lines"]]:
            page.insert_text((36, y), line, fontsize=report.get("size", 11), fontname="cour")
            y += 22
        matrix = pymupdf.Matrix(report.get("zoom", 2.0), report.get("zoom", 2.0)).prerotate(report.get("tilt", 0))
        return page.get_pixmap(matrix=matrix).tobytes("jpeg", jpg_quality=report.get("quality", 90))


def score(expected: dict[str, list], got: list[dict]) -> dict[str, list[str]]:
    read = {r["test"]: [r["value"], r.get("unit")] for r in got}
    return {
        "missed": sorted(t for t in expected if t not in read),
        "wrong": sorted(
            f"{t}: expected {expected[t]}, read {read[t]}" for t in expected if t in read and read[t] != expected[t]
        ),
        "extra": sorted(f"{t}: {read[t]}" for t in read if t not in expected),
    }


def main() -> int:
    load_dotenv()
    from app.config import lab_photo_model_id
    from app.llm import lab_photo

    reports = json.loads(DATASET.read_text(encoding="utf-8"))
    rows = []
    for report in reports:
        got = lab_photo.extract(draw(report))
        rows.append({"id": report["id"], **score(report["expected"], got["results"]), "unread": got["unread"]})
    total = sum(len(r["expected"]) for r in reports)
    errors = {key: sum(len(row[key]) for row in rows) for key in ("missed", "wrong", "extra")}
    summary = {"model": lab_photo_model_id(), "reports": len(reports), "values": total, **errors, "rows": rows}
    out = HERE / "results" / f"lab-photo-{datetime.date.today():%Y-%m-%d}.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for row in rows:
        print(row["id"], {k: v for k, v in row.items() if k != "id" and v} or "ok")
    print(f"values={total} missed={errors['missed']} wrong={errors['wrong']} extra={errors['extra']} -> {out.name}")
    return 0 if not (errors["wrong"] or errors["extra"]) else 1
