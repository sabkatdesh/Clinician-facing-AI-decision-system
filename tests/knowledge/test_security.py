import httpx
import psycopg
import pytest

from app.knowledge.store import TABLES

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("role", ["anon", "authenticated"])
@pytest.mark.parametrize("table", sorted(TABLES))
def test_roles_denied(dev_conn, role, table):
    dev_conn.execute(f"set local role {role}")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        dev_conn.execute(f"select * from knowledge.{table}")


def test_rls_on_no_policies(dev_conn):
    row = dev_conn.execute(
        "select count(*) as tables, count(*) filter (where relrowsecurity) as secured from pg_class c "
        "join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'knowledge' and c.relkind = 'r'"
    ).fetchone()
    assert (row["tables"], row["secured"]) == (len(TABLES), len(TABLES))
    policies = dev_conn.execute("select count(*) as n from pg_policies where schemaname = 'knowledge'").fetchone()
    assert policies["n"] == 0


def test_rest_anon_denied(dev_env):
    key = dev_env["DEV_SUPABASE_ANON_KEY"]
    response = httpx.get(
        dev_env["DEV_SUPABASE_URL"].rstrip("/") + "/rest/v1/sources",
        headers={"apikey": key, "Accept-Profile": "knowledge"},
        timeout=20,
    )
    assert response.status_code >= 400
