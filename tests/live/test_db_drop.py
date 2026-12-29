"""Live, S1: the database drops our connection between two doctor answers and the run still continues.

Real Supabase Postgres, fake model steps, synthetic data, no table writes. It deletes the checkpoint it creates and
terminates only the backends of its own connection pool.
"""

import uuid
from pathlib import Path

import psycopg
import pytest
from dotenv import dotenv_values
from langgraph.types import interrupt

import app.pipeline.checkpoint as checkpoint
import app.pipeline.graph as graph

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

pytestmark = pytest.mark.live


class Step:
    def __init__(self, reply=None):
        self.reply = reply

    def invoke(self, value):
        return self.reply


class Intake:
    def model_dump(self):
        return {}


def _pause_until(key):
    def node(state):
        if state.get(key) is None:
            interrupt({"type": "synthetic"})
        return {}

    return node


def test_run_recovers_after_connection_killed(monkeypatch):
    url = dotenv_values(ENV_FILE).get("SUPABASE_DB_URL")
    if not url:
        pytest.skip("SUPABASE_DB_URL is not set in .env")
    monkeypatch.setattr(checkpoint, "SUPABASE_DB_URL", url)  # read at import by app.config
    monkeypatch.setattr(graph, "structured_chief_complaints", Step(Intake()))
    monkeypatch.setattr(graph, "systemic_examination_recommendation", Step())
    monkeypatch.setattr(graph, "validate_ai_integration_output", lambda output: (True, []))
    for name, key in (
        ("hitl_approval_node", "doctor_approved_recommendation"),
        ("hitl_exam_input_node", "systemic_examination_text"),
    ):
        monkeypatch.setattr(graph.workflow.nodes[name].runnable, "func", _pause_until(key))
    checkpoint.get_checkpointer.cache_clear()
    graph.get_app.cache_clear()
    thread_id = f"m01-db-drop-{uuid.uuid4()}"

    try:
        assert graph.run_pipeline(thread_id, "synthetic complaint")["paused_at"] == "hitl_1_recommendation_approval"

        pool = graph.get_checkpointer().conn
        held = [pool.getconn() for _ in range(max(pool.get_stats().get("pool_available", 1), 1))]
        pids = [conn.execute("select pg_backend_pid() as pid").fetchone()["pid"] for conn in held]
        for conn in held:
            pool.putconn(conn)
        with psycopg.connect(url, autocommit=True, prepare_threshold=None, connect_timeout=10) as admin:
            killed = [admin.execute("select pg_terminate_backend(%s)", (pid,)).fetchone()[0] for pid in pids]
        assert killed and all(killed)

        state = graph.resume_after_approval(thread_id, approved=True)

        assert state["paused_at"] == "hitl_2_exam_input"
    finally:
        graph.get_checkpointer().delete_thread(thread_id)
        graph.get_app.cache_clear()
        checkpoint.get_checkpointer.cache_clear()
