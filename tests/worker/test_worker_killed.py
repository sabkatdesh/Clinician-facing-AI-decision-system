"""A task that is redelivered or retried writes the same rows again, never second copies."""

from types import SimpleNamespace

import pytest

import app.db.supabase_db as db

LOG_TABLES = ("stage_logs", "hitl_logs", "final_reports")


class FakeSupabase:
    """Only what the log writers use: insert and upsert, keyed by id as Postgres would be."""

    def __init__(self):
        self.tables: dict[str, dict] = {name: {} for name in LOG_TABLES}

    def table(self, name):
        rows = self.tables[name]

        def write(row, replace):
            key = row.get("id") or f"random-{len(rows)}"
            assert replace or key not in rows, "duplicate key"
            rows[key] = row
            return SimpleNamespace(execute=lambda: SimpleNamespace(data=[{"id": key}]))

        return SimpleNamespace(insert=lambda row: write(row, False), upsert=lambda row: write(row, True))


@pytest.fixture
def fake(monkeypatch):
    client = FakeSupabase()
    monkeypatch.setattr(db, "get_client", lambda: client)
    return client


def _write_everything():
    db.log_stage("s1", "d1", "stage_1a", {}, {}, started_at=0.0)
    db.log_hitl_pause("s1", "d1", "hitl_1", "hitl_1_recommendation_approval", {}, key="checkpoint-1")
    db.save_final_report("s1", "p1", "d1", {"verdict": "confirmed", "final_diagnosis": "synthetic"})


def test_rerun_writes_no_duplicates(fake):
    _write_everything()
    _write_everything()

    assert {name: len(rows) for name, rows in fake.tables.items()} == dict.fromkeys(LOG_TABLES, 1)


def test_real_second_rows_are_kept(fake):
    db.log_stage("s1", "d1", "differential_node", {}, {}, started_at=0.0)
    db.log_stage("s2", "d1", "differential_node", {}, {}, started_at=0.0)
    db.log_hitl_pause("s1", "d1", "hitl_1", "hitl_1_recommendation_approval", {}, key="checkpoint-1")
    db.log_hitl_pause("s1", "d1", "hitl_1", "hitl_1_recommendation_approval", {}, key="checkpoint-2")

    assert [len(fake.tables[name]) for name in LOG_TABLES[:2]] == [2, 2]
