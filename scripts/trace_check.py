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


def _fetch(client, base: str, path: str, **params):
    response = client.get(f"{base}/api/public/{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def _find_trace(client, base: str, session: str, wait: int):
    deadline = time.time() + wait
    while True:
        traces = _fetch(client, base, "traces", sessionId=session, limit=50).get("data", [])
        if traces:
            full = [_fetch(client, base, f"traces/{t['id']}") for t in traces]
            if any(t.get("observations") for t in full):
                return full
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

    from app.observability.redact import count_secret_hits

    public, secret = os.environ.get("LANGFUSE_PUBLIC_KEY"), os.environ.get("LANGFUSE_SECRET_KEY")
    base = (os.environ.get("LANGFUSE_HOST") or "https://cloud.langfuse.com").rstrip("/")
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
            latency = obs.get("latency")
            ms = f"{latency:.0f}" if isinstance(latency, (int, float)) else "-"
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
