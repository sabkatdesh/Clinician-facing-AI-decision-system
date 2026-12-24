"""A task that is redelivered or retried writes the same rows again, never second copies."""

from types import SimpleNamespace

import pytest

import app.db.supabase_db as db

LOG_TABLES = ("stage_logs", "hitl_logs", "crag_attempts", "final_reports")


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


def _crag():
    return SimpleNamespace(
        verdict="confirmed",
        confidence_score=0.9,
        retry_recommended=False,
        final_diagnosis="synthetic",
        final_diagnosis_confidence=0.9,
    )


@pytest.fixture
def fake(monkeypatch):
    client = FakeSupabase()
    monkeypatch.setattr(db, "get_client", lambda: client)
    return client


def _write_everything(attempt: int = 1):
    db.log_stage("s1", "d1", "stage_1a", {}, {}, started_at=0.0)
    db.log_hitl_pause("s1", "d1", "hitl_1", "hitl_1_recommendation_approval", {}, key="checkpoint-1")
    db.log_crag_attempt("s1", "d1", attempt, _crag())
    db.save_final_report("s1", "p1", "d1", _crag(), True, None, attempt)


def test_rerun_writes_no_duplicates(fake):
    _write_everything()
    _write_everything()

    assert {name: len(rows) for name, rows in fake.tables.items()} == dict.fromkeys(LOG_TABLES, 1)


def test_real_second_attempts_are_kept(fake):
    db.log_crag_attempt("s1", "d1", 1, _crag())
    db.log_crag_attempt("s1", "d1", 2, _crag())
    db.log_stage("s1", "d1", "crag_node_attempt_1", {}, {}, started_at=0.0)
    db.log_stage("s2", "d1", "crag_node_attempt_1", {}, {}, started_at=0.0)
    db.log_hitl_pause("s1", "d1", "hitl_3b", "hitl_3b_crag_missing_data", {}, key="checkpoint-1")
    db.log_hitl_pause("s1", "d1", "hitl_3b", "hitl_3b_crag_missing_data", {}, key="checkpoint-2")

    assert [len(fake.tables[name]) for name in LOG_TABLES[:3]] == [2, 2, 2]
