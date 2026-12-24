"""LIVE: audit the Langfuse trace of one session (M00 checks #4 and #5).

    .venv\\Scripts\\python.exe scripts\\trace_check.py --session m00-smoke-<uuid>

Prints every span (name, type, level, latency) and scans the whole trace for credentials and for payload
content that was not masked. Exit code 1 if either scan finds something, or no trace is found.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

MASK_KEYS = {"redacted", "type", "chars"}
PAYLOAD_FIELDS = ("input", "output", "metadata")


def _is_masked(value) -> bool:
    if value is None or value == "":
        return True
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return "redacted" in value.lower() or value.startswith("<")  # langfuse fallback placeholder
    if isinstance(value, dict):
        return bool(value) is False or set(value) <= MASK_KEYS
    return False


def count_marker(trace: dict, marker: str) -> int:
    """How many times a synthetic marker string appears anywhere in the trace (any field)."""
    return json.dumps(trace, default=str).count(marker) if marker else 0


def _without_platform_fields(obs: dict) -> dict:
    """Drop what Langfuse and the OpenTelemetry SDK add themselves. Nothing here comes from the pipeline's data.

    `projectId` and `metadata.scope` carry the Langfuse *public* key, which identifies the project and is not a secret.
    """
    cleaned = {key: value for key, value in obs.items() if key != "projectId"}
    metadata = cleaned.get("metadata")
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except ValueError:
            return cleaned
    if isinstance(metadata, dict):
        cleaned["metadata"] = {
            key: value
            for key, value in metadata.items()
            if key != "thread_id" and key.split(".")[0] not in ("scope", "resourceAttributes")
        }
    return cleaned


def _milliseconds(obs: dict) -> str:
    try:
        start, end = (datetime.fromisoformat(obs[key].replace("Z", "+00:00")) for key in ("startTime", "endTime"))
    except (KeyError, AttributeError, ValueError):
        return "-"
    return f"{(end - start).total_seconds() * 1000:.0f}"


def _observations(client, base: str, session: str) -> list[dict]:
    """Every span of one session, from the v2 observations API (the v1 trace API was removed on 2026-11-16)."""
    now = datetime.now(timezone.utc)
    params = {
        "filter": json.dumps([{"type": "string", "column": "sessionId", "operator": "=", "value": session}]),
        "fields": "core,basic,time,io,metadata,trace_context",
        "fromStartTime": (now - timedelta(days=1)).isoformat(),
        "toStartTime": (now + timedelta(minutes=5)).isoformat(),
        "limit": 100,
    }
    rows: list[dict] = []
    while True:
        response = client.get(f"{base}/api/public/v2/observations", params=params, timeout=30)
        response.raise_for_status()
        body = response.json()
        rows += body.get("data", [])
        cursor = (body.get("meta") or {}).get("cursor")
        if not cursor:
            return rows
        params = {**params, "cursor": cursor}


def _find_trace(client, base: str, session: str, wait: int):
    deadline = time.time() + wait
    while True:
        traces: dict[str, list[dict]] = {}
        for row in _observations(client, base, session):
            traces.setdefault(row.get("traceId"), []).append(row)
        if traces:
            return [
                {"id": trace_id, "observations": [_without_platform_fields(r) for r in rows]}
                for trace_id, rows in traces.items()
            ]
        if time.time() > deadline:
            return []
        time.sleep(5)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", required=True, help="the thread id printed by trace_smoke.py")
    parser.add_argument("--wait", type=int, default=90, help="seconds to wait for Langfuse ingestion")
    parser.add_argument("--marker", help="synthetic string printed by trace_smoke.py --toy; it must not appear")
    args = parser.parse_args(argv)

    from dotenv import load_dotenv

    load_dotenv()
    import httpx

    from app.config import langfuse_settings
    from app.observability.redact import count_secret_hits

    public, secret = os.environ.get("LANGFUSE_PUBLIC_KEY"), os.environ.get("LANGFUSE_SECRET_KEY")
    base = (langfuse_settings()["host"] or "https://cloud.langfuse.com").rstrip("/")
    if not public or not secret:
        print("FAIL  missing: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY")
        return 1

    with httpx.Client(auth=(public, secret)) as client:
        traces = _find_trace(client, base, args.session, args.wait)
    if not traces:
        print(f"FAIL  no trace with spans found for session {args.session}")
        return 1

    unmasked: list[str] = []
    secret_hits = {"known_secret_values": 0, "jwt": 0, "url_credentials": 0, "bearer_tokens": 0}
    marker_hits = 0
    span_count = 0
    print(f"{'span':<34}{'type':<12}{'level':<9}{'ms':>8}")
    for trace in traces:
        for field in PAYLOAD_FIELDS:
            if not _is_masked(trace.get(field)):
                unmasked.append(f"trace.{field}")
        observations = sorted(trace.get("observations", []), key=lambda o: o.get("startTime") or "")
        for obs in observations:
            span_count += 1
            ms = _milliseconds(obs)
            print(
                f"{(obs.get('name') or '?')[:33]:<34}{(obs.get('type') or '?'):<12}{(obs.get('level') or '-'):<9}{ms:>8}"
            )
            for field in PAYLOAD_FIELDS:
                if not _is_masked(obs.get(field)):
                    unmasked.append(f"{obs.get('name')}.{field}")
        for kind, count in count_secret_hits(json.dumps(trace, default=str)).items():
            secret_hits[kind] += count
        marker_hits += count_marker(trace, args.marker or "")

    total_secret_hits = sum(secret_hits.values())
    print(
        f"\nspans: {span_count}   secret hits: {total_secret_hits} {secret_hits}   unredacted content fields: {len(unmasked)}"
    )
    if unmasked:
        print("unredacted:", ", ".join(unmasked[:15]))
    return 0 if total_secret_hits == 0 and not unmasked and marker_hits == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
