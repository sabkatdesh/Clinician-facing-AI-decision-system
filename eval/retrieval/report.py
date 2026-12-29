"""Result files of the retrieval suite, and the diff against an earlier one. IDs and numbers only, never text."""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

_ID = re.compile(r"^[A-Za-z0-9_.:-]+$")
HARD_ZEROS = {"dose_recall": lambda v: v < 1.0, "unlicensed_served": lambda v: v > 0}


def hard_zero_failures(result: dict) -> list[str]:
    """Never traded for a better average (framework.md)."""
    internal = result.get("system", "").endswith("-internal")  # internal may read unlicensed text (ADR 0008)
    return [
        f"{name} = {result['metrics'][name]['value']}"
        for name, bad in HARD_ZEROS.items()
        if name in result["metrics"]
        and not (internal and name == "unlicensed_served")
        and bad(result["metrics"][name]["value"])
    ]


def write(result: dict, folder: Path, date: str | None = None) -> Path:
    if any(not _ID.match(i) for ids in result.get("misses", {}).values() for i in ids):
        raise ValueError("misses hold IDs only")
    now = datetime.datetime.now(datetime.UTC)
    date = date or now.date().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{date}-{result['commit']}-retrieval-{result['system']}"
    path, n = folder / f"{stem}.json", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}-{n}.json"
    before = previous(folder, result)
    body = result | {"created": now.isoformat()}
    path.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8", newline="\n")
    path.with_suffix(".md").write_text(to_markdown(result, before) + "\n", encoding="utf-8", newline="\n")
    return path


def _hashes(result: dict) -> dict:
    return {name: d["hash"] for name, d in result["datasets"].items()}


def previous(folder: Path, result: dict, ignore: Path | None = None) -> dict | None:
    """The newest result of the same system on exactly the same datasets."""
    found = []
    for path in folder.glob("*-retrieval-*.json"):
        if path == ignore:
            continue
        other = json.loads(path.read_text(encoding="utf-8"))
        if other.get("system") == result["system"] and _hashes(other) == _hashes(result):
            found.append(other)
    return max(found, key=lambda r: r["created"], default=None)


def to_markdown(result: dict, before: dict | None = None) -> str:
    lines = [f"# retrieval, {result['system']}, commit {result['commit']}", ""]
    for name, data in result["datasets"].items():
        lines.append(f"- {name}: version {data['version']}, hash {data['hash']}, {data.get('status', 'draft')}")
    lines += ["", "| metric | value | 95% CI | n | change |", "| --- | --- | --- | --- | --- |"]
    for name, metric in result["metrics"].items():
        value, ci = metric["value"], metric.get("ci")
        old = before["metrics"].get(name) if before else None
        change = f"{value - old['value']:+.3f}" if old and value is not None and old["value"] is not None else ""
        shown = "n/a" if value is None else f"{value:.3f}" if isinstance(value, float) else str(value)
        interval = f"{ci[0]:.3f}-{ci[1]:.3f}" if ci else ""
        lines.append(f"| {name} | {shown} | {interval} | {metric.get('n', '')} | {change} |")
    failures = hard_zero_failures(result)
    lines += ["", "Hard-zero failures: " + (", ".join(failures) if failures else "none")]
    return "\n".join(lines)
