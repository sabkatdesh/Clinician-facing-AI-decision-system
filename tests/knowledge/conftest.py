"""Fixtures for the knowledge tests. `integration` tests use the dev Supabase project and roll everything back."""

from __future__ import annotations

import contextlib
from pathlib import Path
from urllib.parse import urlparse

import pytest

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
MAIN_PROJECT_REF = "futzvzrxmupbnpkymfbf"


def _selected_integration(config) -> bool:
    expression = config.getoption("-m") or ""
    return "integration" in expression and "not integration" not in expression


@pytest.fixture(scope="session")
def dev_env(request) -> dict:
    if not _selected_integration(request.config):
        pytest.skip("dev-database tests run only with `-m integration`")
    from dotenv import dotenv_values

    values = dotenv_values(ENV_FILE, interpolate=False)
    url = (values.get("DEV_SUPABASE_DB_URL") or "").strip()
    if not url:
        pytest.skip("DEV_SUPABASE_DB_URL is not set in .env")
    parts = urlparse(url)
    if url == (values.get("SUPABASE_DB_URL") or "").strip() or MAIN_PROJECT_REF in f"{parts.username}@{parts.hostname}":
        pytest.fail("DEV_SUPABASE_DB_URL points at the main project")
    return values


@pytest.fixture(scope="session")
def migrated(dev_env) -> None:
    """Every migration is applied, whichever test runs first."""
    import psycopg

    from scripts.migrate import up

    with psycopg.connect(dev_env["DEV_SUPABASE_DB_URL"], autocommit=True, prepare_threshold=None) as conn:
        up(conn)


@pytest.fixture
def dev_conn(dev_env, migrated):
    """One connection inside a transaction that is always rolled back."""
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(dev_env["DEV_SUPABASE_DB_URL"], autocommit=True, row_factory=dict_row) as conn:
        with conn.transaction(force_rollback=True):
            yield conn


class OneConnectionPool:
    def __init__(self, conn):
        self.conn = conn

    @contextlib.contextmanager
    def connection(self):
        yield self.conn


@pytest.fixture
def store(dev_conn):
    from app.knowledge.store import KnowledgeStore

    return KnowledgeStore(OneConnectionPool(dev_conn))
