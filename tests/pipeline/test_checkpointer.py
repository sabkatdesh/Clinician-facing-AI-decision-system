"""S1: the checkpointer uses a pool that replaces dead connections."""

from types import SimpleNamespace

import psycopg
import pytest
from psycopg.pq import TransactionStatus

from app.errors import ConfigError
from app.pipeline import checkpoint


class FakeConnection:
    def __init__(self):
        self.dead = False
        self.closed = False
        self.broken = False
        self.autocommit = True
        self.pgconn = SimpleNamespace(transaction_status=TransactionStatus.IDLE)

    @classmethod
    def connect(cls, conninfo="", **kwargs):
        return cls()

    def execute(self, query, *args):
        if self.dead:
            self.pgconn.transaction_status = TransactionStatus.UNKNOWN  # as libpq does
            raise psycopg.OperationalError("server closed the connection unexpectedly")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def rollback(self):
        pass

    def commit(self):
        pass

    def close(self):
        self.closed = True


def test_dead_connection_is_replaced():
    pool = checkpoint.build_pool("postgresql://synthetic", connection_class=FakeConnection)
    try:
        pool.wait(timeout=10)
        with pool.connection() as first:
            pass
        first.dead = True  # Supabase dropped the idle connection
        for _ in range(3):
            with pool.connection() as later:
                assert later is not first and not later.dead
    finally:
        pool.close()


def test_pool_settings():
    pool = checkpoint.build_pool("postgresql://synthetic", connection_class=FakeConnection)
    try:
        assert (pool.min_size, pool.max_size, pool.max_idle) == (1, 5, 300)
        assert pool.kwargs["autocommit"] is True and pool.kwargs["prepare_threshold"] is None
    finally:
        pool.close()


def test_missing_database_url_is_a_typed_error_only_when_used():
    checkpoint.get_checkpointer.cache_clear()
    with pytest.raises(ConfigError):
        checkpoint.get_checkpointer()
