"""S2/S3: only transient errors are retried, a retry continues from the checkpoint, and a session fails once."""

import httpx
import psycopg
import pytest
from botocore.exceptions import ClientError, ConnectTimeoutError, EndpointConnectionError, ReadTimeoutError
from langgraph.checkpoint.memory import InMemorySaver

import app.db.supabase_db as db
import app.pipeline.graph as graph
from app.errors import ConfigError, LLMOutputError, error_code, is_transient, user_message
from app.schemas.clinical import IntakeSummary
from app.worker.celery_app import run_pipeline_task


def _aws(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": "synthetic"}}, "Converse")


def _wrapped(cause: BaseException) -> Exception:
    try:
        raise RuntimeError("wrapper") from cause
    except RuntimeError as exc:
        return exc


TRANSIENT = [
    psycopg.OperationalError("synthetic"),
    httpx.ConnectError("synthetic"),
    ConnectionError("synthetic"),
    _aws("ThrottlingException"),
    _aws("ServiceUnavailableException"),
    EndpointConnectionError(endpoint_url="https://example.invalid"),
    _wrapped(psycopg.OperationalError("synthetic")),
]
PERMANENT = [
    ValueError("synthetic"),
    KeyError("synthetic"),
    ConfigError("synthetic"),
    LLMOutputError("stage_1a", "synthetic"),
    _aws("AccessDeniedException"),
    _aws("ValidationException"),
    ReadTimeoutError(endpoint_url="https://example.invalid"),
    ConnectTimeoutError(endpoint_url="https://example.invalid"),
]


@pytest.mark.parametrize("exc", TRANSIENT, ids=lambda e: type(e).__name__)
def test_transient_errors_retry(exc):
    assert is_transient(exc)


@pytest.mark.parametrize("exc", PERMANENT, ids=lambda e: type(e).__name__)
def test_permanent_errors_do_not_retry(exc):
    assert not is_transient(exc)


def test_codes_and_messages_are_safe():
    assert error_code(LLMOutputError("stage_1a", "x")) == "llm_output_invalid"
    assert error_code(ReadTimeoutError(endpoint_url="u")) == "llm_timeout"
    assert error_code(ValueError("patient text")) == "internal_error"
    assert "patient text" not in user_message("internal_error")
    assert user_message("never_seen") == user_message("internal_error")


@pytest.fixture
def failures(monkeypatch):
    written: list[tuple[str, str]] = []
    monkeypatch.setattr(db, "fail_session", lambda session_id, error: written.append((session_id, error)))
    monkeypatch.setattr(db, "update_session_stage", lambda *a, **k: None)
    return written


def _run_task():
    return run_pipeline_task.apply(args=("thread-1", "synthetic complaint", "doctor-1", "session-1", "patient-1"))


def test_fail_session_only_after_final_attempt(monkeypatch, failures):
    calls = []

    def broken(**kwargs):
        calls.append(1)
        raise ConnectionError("synthetic")

    monkeypatch.setattr(graph, "run_pipeline", broken)

    result = _run_task()

    assert result.failed()
    assert len(calls) == 4  # first attempt + 3 retries
    assert failures == [("session-1", "error:service_unavailable")]


def test_permanent_error_fails_at_once_without_leaking_text(monkeypatch, failures):
    calls = []

    def broken(**kwargs):
        calls.append(1)
        raise ValueError("synthetic clinical text")

    monkeypatch.setattr(graph, "run_pipeline", broken)

    result = _run_task()

    assert len(calls) == 1
    assert failures == [("session-1", "error:internal_error")]
    assert "synthetic clinical text" not in str(result.result)


class _Stage:
    def __init__(self, fail_times: int = 0):
        self.calls = 0
        self.fail_times = fail_times

    def invoke(self, value):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ConnectionError("synthetic")
        return IntakeSummary()


def test_retry_continues_from_checkpoint(monkeypatch, failures):
    saver = InMemorySaver()
    first, second = _Stage(), _Stage(fail_times=1)
    monkeypatch.setattr(graph, "get_checkpointer", lambda: saver)
    monkeypatch.setattr(graph, "structured_chief_complaints", first)
    monkeypatch.setattr(graph, "systemic_examination_recommendation", second)
    monkeypatch.setattr(graph, "validate_ai_integration_output", lambda rec: (True, []))
    monkeypatch.setattr(graph.workflow.nodes["hitl_approval_node"].runnable, "func", lambda state: {})

    def stop(state):
        raise KeyError("stop here")

    monkeypatch.setattr(graph.workflow.nodes["hitl_exam_input_node"].runnable, "func", stop)
    graph.get_app.cache_clear()
    try:
        with pytest.raises(ConnectionError):
            graph.run_pipeline("thread-retry", "synthetic complaint")
        with pytest.raises(KeyError):
            graph.run_pipeline("thread-retry", "synthetic complaint")
    finally:
        graph.get_app.cache_clear()

    assert first.calls == 1  # stage_1a was not run again
    assert second.calls == 2
