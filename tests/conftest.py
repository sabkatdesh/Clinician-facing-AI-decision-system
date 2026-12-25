"""Offline test harness (M00). See docs/testing.md.

This file runs before any test module imports `app`, so it can neutralize the import-time side
effects of app/config.py:

1. `dotenv.load_dotenv` becomes a no-op, so the real `.env` is never read.
2. Every service / secret env var is removed.
3. Outbound sockets are blocked (loopback only) unless the test is marked `live`.
4. Every module must import without env or network (S8); tests/test_import_hygiene.py proves it.
"""

from __future__ import annotations

import ipaddress
import json
import os
import socket
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"

# Env names that must never leak into an offline test (prefixes + exact names).
SERVICE_ENV_PREFIXES = (
    "AZURE_",
    "SUPABASE_",
    "LANGFUSE_",
    "LANGSMITH_",
    "LANGCHAIN_",
    "WEAVIATE_",
    "UPSTASH_",
    "COHERE_",
    "GOOGLE_",
    "GROQ_",
    "HF_",
    "OPENAI_",
    "AWS_",
    "BEDROCK_",
    "LLM_",
    "DEV_",
    "KNOWLEDGE_",
    "EMBEDDING_",
)
SERVICE_ENV_NAMES = ("COLLECTION_NAME", "DOC_PATH", "ALLOWED_ORIGINS", "APP_ENV")

TEST_LAYER_MARKERS = ("unit", "integration", "live", "eval")

# boto3 builds a client only with some credentials; offline tests get these, never the developer's own.
PLACEHOLDER_AWS = {
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
    "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
    "AWS_CONFIG_FILE": os.devnull,
    "AWS_EC2_METADATA_DISABLED": "true",
}


class NetworkBlocked(RuntimeError):
    """Raised when an offline test tries to open a non-loopback connection."""


def _is_service_env(name: str) -> bool:
    return name.startswith(SERVICE_ENV_PREFIXES) or name in SERVICE_ENV_NAMES


def _strip_service_env() -> None:
    for name in [n for n in os.environ if _is_service_env(n)]:
        del os.environ[name]


def _neutralize_dotenv():
    import dotenv
    import dotenv.main

    real = dotenv.load_dotenv

    def _noop(*args, **kwargs):  # noqa: ANN002, ANN003
        return False

    dotenv.load_dotenv = _noop
    dotenv.main.load_dotenv = _noop
    return real


# Module level on purpose: this must happen before any test module imports `app`.
_strip_service_env()
REAL_LOAD_DOTENV = _neutralize_dotenv()


def _is_loopback(address) -> bool:
    if isinstance(address, (str, bytes)):  # AF_UNIX
        return True
    host = address[0]
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def _offline_env(request, monkeypatch):
    """Start every test with no service or secret env vars, and no real AWS login unless it is `live`."""
    for name in [n for n in os.environ if _is_service_env(n)]:
        monkeypatch.delenv(name)
    if not request.node.get_closest_marker("live"):
        for name, value in PLACEHOLDER_AWS.items():
            monkeypatch.setenv(name, value)


@pytest.fixture(autouse=True)
def _network_guard(request, monkeypatch):
    """Block non-loopback sockets, unless the test is marked `live` or `integration` (dev database)."""
    if request.node.get_closest_marker("live") or request.node.get_closest_marker("integration"):
        yield
        return

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex

    def guarded_connect(self, address):
        if not _is_loopback(address):
            raise NetworkBlocked(f"network blocked in offline tests: {address!r}")
        return real_connect(self, address)

    def guarded_connect_ex(self, address):
        if not _is_loopback(address):
            raise NetworkBlocked(f"network blocked in offline tests: {address!r}")
        return real_connect_ex(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    yield


def pytest_collection_modifyitems(items):
    for item in items:
        if not any(item.get_closest_marker(m) for m in TEST_LAYER_MARKERS):
            item.add_marker(pytest.mark.unit)


@pytest.fixture
def load_fixture():
    """Load a synthetic JSON fixture from tests/fixtures/ by file name (without .json)."""

    def _load(name: str) -> dict:
        return json.loads((FIXTURES_DIR / f"{name}.json").read_text(encoding="utf-8"))

    return _load
