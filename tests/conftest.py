"""Offline test harness (M00). See docs/testing.md.

This file runs before any test module imports `app`, so it can neutralize the import-time side
effects of known-issue S8 without touching app code:

1. `dotenv.load_dotenv` becomes a no-op, so the real `.env` is never read.
2. Every service / secret env var is removed.
3. Outbound sockets are blocked (loopback only) unless the test is marked `live`.
4. The modules that do work at import time are never allowed into `sys.modules`.
"""

from __future__ import annotations

import ipaddress
import json
import os
import socket
import sys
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
)
SERVICE_ENV_NAMES = ("COLLECTION_NAME", "DOC_PATH", "ALLOWED_ORIGINS", "APP_ENV")

# Modules with import-time side effects (S8 + their transitive importers). Never import offline.
FORBIDDEN_MODULES = (
    "app.pipeline.graph",
    "app.pipeline.crag",
    "app.db.supabase_db",
    "app.api.server",
    "app.worker.celery_app",
    "app.llm.clients",
    "app.llm.prompts",
    "app.retrieval.chapters",
)

TEST_LAYER_MARKERS = ("unit", "integration", "live", "eval")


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
def _offline_env(monkeypatch):
    """Start every test with no service or secret env vars."""
    for name in [n for n in os.environ if _is_service_env(n)]:
        monkeypatch.delenv(name)


@pytest.fixture(autouse=True)
def _network_guard(request, monkeypatch):
    """Block non-loopback sockets, unless the test is marked `live`."""
    if request.node.get_closest_marker("live"):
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


@pytest.fixture(autouse=True)
def _no_side_effect_imports(request):
    """Fail a test that pulled an S8 module into the process."""
    yield
    if request.node.get_closest_marker("live") or request.node.get_closest_marker("integration"):
        return
    loaded = [m for m in FORBIDDEN_MODULES if m in sys.modules]
    if loaded:
        for module in loaded:
            sys.modules.pop(module, None)
        pytest.fail(f"offline test imported modules with import-time side effects (S8): {loaded}")


def pytest_collection_modifyitems(items):
    for item in items:
        if not any(item.get_closest_marker(m) for m in TEST_LAYER_MARKERS):
            item.add_marker(pytest.mark.unit)


def pytest_collection_finish(session):
    loaded = [m for m in FORBIDDEN_MODULES if m in sys.modules]
    if loaded:
        raise pytest.UsageError(f"test collection imported S8 modules (import-time side effects): {loaded}")


@pytest.fixture
def load_fixture():
    """Load a synthetic JSON fixture from tests/fixtures/ by file name (without .json)."""

    def _load(name: str) -> dict:
        return json.loads((FIXTURES_DIR / f"{name}.json").read_text(encoding="utf-8"))

    return _load
