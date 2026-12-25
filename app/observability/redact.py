"""Secret scrubbing helpers (stdlib only). Shared by tracing and scripts/doctor.py.

Rule: nothing that looks like a credential may leave the process in a trace, a log line or a printed error.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from typing import Any

REDACTED = "[REDACTED]"

# Environment variables whose *values* are secrets (names only here; see docs/architecture/env.md).
SECRET_ENV_NAMES = (
    "AZURE_OPENAI_API_KEY",
    "SUPABASE_SERVICE_KEY",
    "SUPABASE_ANON_KEY",
    "SUPABASE_DB_URL",
    "UPSTASH_REDIS_URL",
    "COHERE_API_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "GOOGLE_API_KEY",
    "GROQ_API_KEY",
    "HF_API_KEY",
)
_MIN_SECRET_LENGTH = 8
# Also scrubbed: any variable named like a key, so one left in .env for a removed service never leaks.
_SECRET_ENV_SUFFIXES = ("_API_KEY", "_SECRET_KEY", "_SERVICE_KEY", "_SECRET_ACCESS_KEY", "_TOKEN")

_URL_CREDENTIALS = re.compile(r"(?P<scheme>[A-Za-z][A-Za-z0-9+.\-]*://)[^\s/@:]+:[^\s/@]+@")
_JWT = re.compile(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+")
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=\-]+")
_KEY_PAIR = re.compile(
    r"(?i)\b(?P<key>api[-_]?key|apikey|secret|password|passwd|token)\b(?P<sep>\s*[:=]\s*)(?P<quote>['\"]?)[^\s'\",;&]+"
)
_SECRET_KEY_NAME = re.compile(
    r"^(authorization|password|passwd|secret|token|api[_-]?key|apikey|(access|auth|refresh)[_-]?token)$"
    r"|[_-](secret|password|api[_-]?key)$",
    re.IGNORECASE,
)
_MAX_DEPTH = 20


def known_secret_values(environ: Mapping[str, str] | None = None) -> list[str]:
    """Values of the secret env vars that are set, longest first (so a long value wins over a prefix)."""
    environ = os.environ if environ is None else environ
    names = set(SECRET_ENV_NAMES) | {name for name in environ if name.endswith(_SECRET_ENV_SUFFIXES)}
    values = {environ.get(name, "").strip() for name in names}
    return sorted((v for v in values if len(v) >= _MIN_SECRET_LENGTH), key=len, reverse=True)


def scrub_text(text: str, secrets: Iterable[str] | None = None) -> str:
    """Remove known secret values and anything shaped like a credential from `text`."""
    for secret in known_secret_values() if secrets is None else secrets:
        if secret:
            text = text.replace(secret, REDACTED)
    text = _URL_CREDENTIALS.sub(lambda m: f"{m.group('scheme')}{REDACTED}@", text)
    text = _JWT.sub(REDACTED, text)
    text = _BEARER.sub(f"Bearer {REDACTED}", text)
    return _KEY_PAIR.sub(lambda m: f"{m.group('key')}{m.group('sep')}{m.group('quote')}{REDACTED}", text)


def scrub(obj: Any, secrets: Iterable[str] | None = None, _depth: int = 0) -> Any:
    """Recursively scrub strings inside dicts, lists and tuples. Other objects are returned unchanged."""
    if _depth > _MAX_DEPTH:
        return REDACTED
    secrets = known_secret_values() if secrets is None else list(secrets)
    if isinstance(obj, str):
        return scrub_text(obj, secrets)
    if isinstance(obj, Mapping):
        return {
            key: REDACTED
            if isinstance(key, str) and _SECRET_KEY_NAME.search(key)
            else scrub(value, secrets, _depth + 1)
            for key, value in obj.items()
        }
    if isinstance(obj, list):
        return [scrub(item, secrets, _depth + 1) for item in obj]
    if isinstance(obj, tuple):
        return tuple(scrub(item, secrets, _depth + 1) for item in obj)
    return obj


def count_secret_hits(text: str, secrets: Iterable[str] | None = None) -> dict[str, int]:
    """How many credentials of each kind appear in `text`. Used by scripts/trace_check.py to audit a trace."""
    exact = sum(text.count(s) for s in (known_secret_values() if secrets is None else secrets) if s)
    return {
        "known_secret_values": exact,
        "jwt": len(_JWT.findall(text)),
        "url_credentials": len(_URL_CREDENTIALS.findall(text)),
        "bearer_tokens": len(_BEARER.findall(text)),
    }
