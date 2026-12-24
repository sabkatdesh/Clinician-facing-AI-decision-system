"""S4: a slow or hanging model call ends in one typed failure. Celery time limits do nothing under `-P solo`."""

import pytest
from botocore.exceptions import ReadTimeoutError
from langchain_core.messages import AIMessage

import app.db.supabase_db as db
import app.deadline as deadline
import app.llm.clients as clients
import app.pipeline.graph as graph
from app.errors import PipelineTimeout
from app.worker.celery_app import celery_app, run_pipeline_task


@pytest.fixture
def failures(monkeypatch):
    written: list[str] = []
    monkeypatch.setattr(db, "fail_session", lambda session_id, error: written.append(error))
    monkeypatch.setattr(db, "update_session_stage", lambda *a, **k: None)
    return written


def _run_task():
    return run_pipeline_task.apply(args=("thread-1", "synthetic complaint", "doctor-1", "session-1", "patient-1"))


def test_slow_llm_marks_failed_once(monkeypatch, failures):
    calls = []

    def slow(**kwargs):
        calls.append(1)
        raise ReadTimeoutError(endpoint_url="https://example.invalid")

    monkeypatch.setattr(graph, "run_pipeline", slow)

    _run_task()

    assert len(calls) == 1
    assert failures == ["error:llm_timeout"]


def test_deadline_stops_run_under_solo(monkeypatch, failures):
    clock = [1000.0]
    monkeypatch.setattr(deadline.time, "monotonic", lambda: clock[0])
    model_calls = []

    class Model:
        def invoke(self, value, config=None):
            model_calls.append(1)
            clock[0] += deadline.PIPELINE_DEADLINE_SECONDS + 1
            return AIMessage(content="ok")

    monkeypatch.setattr(clients, "get_llm", lambda: Model())

    def two_calls(**kwargs):
        clients.GPT_OSS_120B.invoke("synthetic")
        clients.GPT_OSS_120B.invoke("synthetic")

    monkeypatch.setattr(graph, "run_pipeline", two_calls)

    _run_task()

    assert len(model_calls) == 1
    assert failures == ["error:pipeline_timeout"]


def test_deadline_is_checked_before_each_node():
    token_clock = deadline.task_deadline(seconds=-1)
    with token_clock, pytest.raises(PipelineTimeout):
        graph.workflow.nodes["stage_1a"].runnable.invoke({"chief_complain": "synthetic"})


def test_no_deadline_outside_a_task():
    deadline.check()


def test_celery_limits():
    conf = celery_app.conf
    assert deadline.PIPELINE_DEADLINE_SECONDS == 900
    assert (conf.task_soft_time_limit, conf.task_time_limit) == (1300, 1360)
    assert conf.broker_transport_options["visibility_timeout"] == 1800 > conf.task_time_limit


def test_supabase_client_has_a_timeout(monkeypatch):
    seen = {}
    monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "synthetic")
    monkeypatch.setattr(db, "_client", None)
    monkeypatch.setattr(db, "create_client", lambda url, key, options=None: seen.update(options=options) or object())

    db.get_client()

    assert seen["options"].postgrest_client_timeout == 15
