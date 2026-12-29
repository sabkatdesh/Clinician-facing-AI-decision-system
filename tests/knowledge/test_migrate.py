import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TABLES = {
    "sources", "documents", "diseases", "sections", "chunks", "kb_tables", "figures",
    "cards", "card_fields", "card_citations", "card_reviews",
}  # fmt: skip
RETRIEVAL_TABLES = {"card_index", "disease_sections"}  # 0004


def _load():
    spec = importlib.util.spec_from_file_location("migrate_under_test", ROOT / "scripts" / "migrate.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


migrate = _load()


def test_migrations_pair_up_and_down_and_cover_every_table():
    (first, *_) = migrate.load_migrations()
    assert first.version == "0001"
    assert first.down_sql.strip()
    for table in TABLES:
        assert f"create table knowledge.{table} " in first.up_sql
        assert f"alter table knowledge.{table} enable row level security" in first.up_sql


def test_main_needs_flag():
    with pytest.raises(migrate.MigrationError):
        migrate.guard("up", "main", yes_main=False)
    migrate.guard("up", "main", yes_main=True)
    migrate.guard("up", "dev", yes_main=False)


def test_down_on_main_refused():
    with pytest.raises(migrate.MigrationError):
        migrate.guard("down", "main", yes_main=True)


def test_checksum_mismatch(tmp_path):
    (tmp_path / "0001_x.up.sql").write_text("select 1;", encoding="utf-8")
    (tmp_path / "0001_x.down.sql").write_text("select 1;", encoding="utf-8")
    (migration,) = migrate.load_migrations(tmp_path)
    migrate.check_applied([migration], {"0001": migration.checksum})
    with pytest.raises(migrate.MigrationError):
        migrate.check_applied([migration], {"0001": "something else"})


def test_checksum_ignores_line_endings(tmp_path):
    for folder, ending in (("lf", b"\n"), ("crlf", b"\r\n")):
        (tmp_path / folder).mkdir()
        for suffix in ("up", "down"):
            (tmp_path / folder / f"0001_x.{suffix}.sql").write_bytes(b"select" + ending + b"1;" + ending)
    assert (
        migrate.load_migrations(tmp_path / "lf")[0].checksum == migrate.load_migrations(tmp_path / "crlf")[0].checksum
    )


def test_the_applied_migration_did_not_change():
    """0001 is already in both databases: editing it would stop every later migration."""
    first = migrate.load_migrations()[0]
    assert first.checksum == "ba23bce2f29e39e2ada9b46d4234b4d8aab85b4aab628c2abae94afa8191ee08"


def test_down_drops_every_added_column():
    import re

    second = migrate.load_migrations()[1]
    assert second.version == "0002"
    added = re.findall(r"add column (\w+)", second.up_sql)
    assert len(added) == 21
    assert sorted(added) == sorted(re.findall(r"drop column (\w+)", second.down_sql))
    assert sorted(re.findall(r"create index (\w+)", second.up_sql)) == sorted(
        re.findall(r"drop index knowledge\.(\w+)", second.down_sql)
    )


def test_cards_down_drops_every_added_column():
    import re

    third = migrate.load_migrations()[2]
    assert third.version == "0003"
    added = re.findall(r"add column (\w+)", third.up_sql)
    assert len(added) == 12
    assert sorted(added) == sorted(re.findall(r"drop column (\w+)", third.down_sql))


def test_store_may_write_every_added_column():
    import re

    from app.knowledge.store import TABLES as WRITABLE

    for statement in ";".join(m.up_sql for m in migrate.load_migrations()[1:]).split(";"):
        if table := re.search(r"alter table knowledge\.(\w+)", statement):
            assert set(re.findall(r"add column (\w+)", statement)) <= WRITABLE[table[1]]


def test_retrieval_tables_are_locked_and_dropped():
    fourth = migrate.load_migrations()[3]
    assert fourth.version == "0004"
    for table in RETRIEVAL_TABLES:
        assert f"create table knowledge.{table} " in fourth.up_sql
        assert f"alter table knowledge.{table} enable row level security" in fourth.up_sql
        assert f"drop table knowledge.{table}" in fourth.down_sql


@pytest.mark.integration
def test_retrieval_down_and_up(dev_conn):
    """0004 down and up again beside real books and cards. Everything is rolled back."""
    fourth = migrate.load_migrations()[3]

    def tables():
        rows = dev_conn.execute("select tablename from pg_tables where schemaname = 'knowledge'").fetchall()
        return {row["tablename"] for row in rows}

    dev_conn.execute(fourth.down_sql)
    assert tables() == TABLES
    dev_conn.execute(fourth.up_sql)
    assert tables() == TABLES | RETRIEVAL_TABLES


@pytest.mark.integration
def test_up_down_up(dev_env):
    import psycopg

    def tables(conn):
        rows = conn.execute("select tablename from pg_tables where schemaname = 'knowledge'").fetchall()
        return {row[0] for row in rows}

    def columns(conn):
        rows = conn.execute(
            "select table_name, column_name from information_schema.columns where table_schema = 'knowledge'"
        ).fetchall()
        return set(rows)

    with psycopg.connect(dev_env["DEV_SUPABASE_DB_URL"], autocommit=True) as conn:
        migrate.up(conn)
        for table in tables(conn):  # never drop a dev database that holds ingested content
            if conn.execute(f"select count(*) from knowledge.{table}").fetchone()[0]:
                pytest.skip(f"knowledge.{table} has rows: this test drops every table")
        assert tables(conn) == TABLES | RETRIEVAL_TABLES
        everything = columns(conn)
        migrate.down(conn, 1)
        assert tables(conn) == TABLES
        full = columns(conn)
        migrate.down(conn, 1)
        assert len(full - columns(conn)) == 12
        full = columns(conn)
        migrate.down(conn, 1)
        assert tables(conn) == TABLES
        assert len(full - columns(conn)) == 21
        migrate.down(conn, 1)
        assert tables(conn) == set()
        migrate.up(conn)
        assert tables(conn) == TABLES | RETRIEVAL_TABLES
        assert columns(conn) >= everything


@pytest.mark.integration
def test_cards_down_and_up_keeps_books(dev_conn):
    """0003 down and up again on a database with books in it. Everything is rolled back."""
    third = migrate.load_migrations()[2]

    def columns():
        rows = dev_conn.execute(
            "select table_name, column_name from information_schema.columns where table_schema = 'knowledge'"
        ).fetchall()
        return {(row["table_name"], row["column_name"]) for row in rows}

    before = columns()
    dev_conn.execute("delete from knowledge.card_reviews")
    dev_conn.execute("delete from knowledge.cards")
    dev_conn.execute(third.down_sql)
    assert len(before - columns()) == 12
    dev_conn.execute(third.up_sql)
    assert columns() == before
