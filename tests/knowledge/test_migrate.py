import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TABLES = {
    "sources", "documents", "diseases", "sections", "chunks", "kb_tables", "figures",
    "cards", "card_fields", "card_citations", "card_reviews",
}  # fmt: skip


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


@pytest.mark.integration
def test_up_down_up(dev_env):
    import psycopg

    def tables(conn):
        rows = conn.execute("select tablename from pg_tables where schemaname = 'knowledge'").fetchall()
        return {row[0] for row in rows}

    with psycopg.connect(dev_env["DEV_SUPABASE_DB_URL"], autocommit=True) as conn:
        migrate.up(conn)
        for table in tables(conn):  # never drop a dev database that holds ingested content
            assert conn.execute(f"select count(*) from knowledge.{table}").fetchone()[0] == 0, f"{table} has rows"
        assert tables(conn) == TABLES
        migrate.down(conn, 1)
        assert tables(conn) == set()
        migrate.up(conn)
        assert tables(conn) == TABLES
