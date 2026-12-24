"""LangGraph checkpointer on a health-checked Postgres connection pool (S1). Built on first use (S8)."""

import atexit
import functools

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import SUPABASE_DB_URL
from app.errors import ConfigError


def build_pool(conninfo: str, connection_class: type = Connection) -> ConnectionPool:
    return ConnectionPool(
        conninfo,
        connection_class=connection_class,
        min_size=1,
        max_size=5,
        max_idle=300,  # drop idle connections before Supabase does
        timeout=15,  # longest wait for a connection
        check=ConnectionPool.check_connection,  # a dead connection is replaced on checkout
        kwargs={
            "autocommit": True,
            "prepare_threshold": None,  # safe behind the Supabase pooler
            "row_factory": dict_row,
            "connect_timeout": 10,
        },
        open=True,
    )


@functools.lru_cache(maxsize=1)
def get_checkpointer() -> PostgresSaver:
    if not SUPABASE_DB_URL:
        raise ConfigError("SUPABASE_DB_URL is not set")
    pool = build_pool(SUPABASE_DB_URL)
    atexit.register(pool.close)
    saver = PostgresSaver(pool)
    saver.setup()
    return saver
