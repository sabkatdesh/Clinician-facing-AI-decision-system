"""Plain-SQL migrations for the knowledge schema: `status`, `up`, `down <n>` (M02).

    .venv\\Scripts\\python.exe scripts\\migrate.py up                        # dev project (DEV_SUPABASE_DB_URL)
    .venv\\Scripts\\python.exe scripts\\migrate.py up --target main --yes-main

Files are db/migrations/NNNN_name.up.sql and .down.sql. Each runs in one transaction. The ledger is
ops.schema_migrations; a file that changed after it was applied stops the run. `down` is refused on main.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "db" / "migrations"
URL_NAMES = {"dev": "DEV_SUPABASE_DB_URL", "main": "SUPABASE_DB_URL"}
LOCK_KEY = 20261225

LEDGER_SQL = """
create schema if not exists ops;
revoke all on schema ops from public, anon, authenticated;
create table if not exists ops.schema_migrations (
    version text primary key,
    name text not null,
    checksum text not null,
    applied_at timestamptz not null default now()
);
alter table ops.schema_migrations enable row level security;
revoke all on ops.schema_migrations from public, anon, authenticated;
"""


class MigrationError(Exception):
    pass


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    up_sql: str
    down_sql: str
    checksum: str


def load_migrations(folder: Path = MIGRATIONS_DIR) -> list[Migration]:
    migrations = []
    for up_file in sorted(folder.glob("*.up.sql")):
        stem = up_file.name.removesuffix(".up.sql")
        version, _, name = stem.partition("_")
        down_file = folder / f"{stem}.down.sql"
        if not down_file.exists():
            raise MigrationError(f"{stem} has no down file")
        up_sql = up_file.read_text(encoding="utf-8")  # universal newlines: the checksum is the same on Windows
        checksum = hashlib.sha256(up_sql.encode()).hexdigest()
        migrations.append(Migration(version, name, up_sql, down_file.read_text(encoding="utf-8"), checksum))
    return migrations


def guard(command: str, target: str, *, yes_main: bool) -> None:
    if target != "main" or command == "status":
        return
    if command == "down":
        raise MigrationError("down is refused on the main project")
    if not yes_main:
        raise MigrationError("the main project needs --yes-main")


def check_applied(migrations: list[Migration], applied: dict[str, str]) -> None:
    known = {m.version: m for m in migrations}
    for version, checksum in applied.items():
        if version not in known:
            raise MigrationError(f"{version} is applied but has no file")
        if known[version].checksum != checksum:
            raise MigrationError(f"{version} changed after it was applied")


def _applied(conn) -> dict[str, str]:
    rows = conn.execute("select version, checksum from ops.schema_migrations").fetchall()
    return {row[0]: row[1] for row in rows}


def _ledger(conn) -> None:
    with conn.transaction():
        conn.execute("select pg_advisory_xact_lock(%s)", (LOCK_KEY,))
        conn.execute(LEDGER_SQL)


def up(conn, folder: Path = MIGRATIONS_DIR) -> list[str]:
    migrations = load_migrations(folder)
    _ledger(conn)
    done = []
    for migration in migrations:
        with conn.transaction():
            conn.execute("select pg_advisory_xact_lock(%s)", (LOCK_KEY,))
            applied = _applied(conn)
            check_applied(migrations, applied)
            if migration.version in applied:
                continue
            conn.execute(migration.up_sql)
            conn.execute(
                "insert into ops.schema_migrations (version, name, checksum) values (%s, %s, %s)",
                (migration.version, migration.name, migration.checksum),
            )
            done.append(migration.version)
    return done


def down(conn, count: int, folder: Path = MIGRATIONS_DIR) -> list[str]:
    migrations = {m.version: m for m in load_migrations(folder)}
    _ledger(conn)
    done = []
    for _ in range(count):
        with conn.transaction():
            conn.execute("select pg_advisory_xact_lock(%s)", (LOCK_KEY,))
            applied = _applied(conn)
            check_applied(list(migrations.values()), applied)
            if not applied:
                break
            version = max(applied)
            conn.execute(migrations[version].down_sql)
            conn.execute("delete from ops.schema_migrations where version = %s", (version,))
            done.append(version)
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "up", "down"))
    parser.add_argument("count", type=int, nargs="?", default=1, help="how many to roll back")
    parser.add_argument("--target", choices=tuple(URL_NAMES), default="dev")
    parser.add_argument("--yes-main", action="store_true")
    args = parser.parse_args(argv)

    import psycopg
    from dotenv import dotenv_values

    try:
        guard(args.command, args.target, yes_main=args.yes_main)
        name = URL_NAMES[args.target]
        url = (dotenv_values(ROOT / ".env", interpolate=False).get(name) or "").strip()
        if not url:
            raise MigrationError(f"{name} is not set in .env")
        with psycopg.connect(url, autocommit=True, prepare_threshold=None, connect_timeout=10) as conn:
            if args.command == "up":
                print("applied:", up(conn) or "nothing")
            elif args.command == "down":
                print("rolled back:", down(conn, args.count) or "nothing")
            else:
                _ledger(conn)
                applied = _applied(conn)
                for migration in load_migrations():
                    print(migration.version, migration.name, "applied" if migration.version in applied else "pending")
    except MigrationError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except psycopg.Error as exc:  # never print the URL
        print(f"database error: {type(exc).__name__} {exc.sqlstate or ''}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
