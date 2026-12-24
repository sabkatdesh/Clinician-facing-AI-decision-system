"""trace_check must audit the same Langfuse host the pipeline sends to."""

import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "scripts" / "trace_check.py"


def test_base_url_variable_is_honoured(monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("trace_check_under_test", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    seen = []
    monkeypatch.setattr(module, "_find_trace", lambda client, base, session, wait: seen.append(base) or [])
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "synthetic-public")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "synthetic-secret")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://us.example.test/")

    assert module.main(["--session", "synthetic"]) == 1
    assert seen == ["https://us.example.test"]


class _Response:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


class _Pages:
    def __init__(self, *pages):
        self.pages = list(pages)
        self.requests = []

    def get(self, url, params=None, timeout=None):
        self.requests.append((url, dict(params)))
        return _Response(self.pages.pop(0))


def test_spans_are_read_from_the_v2_observations_api_and_grouped_by_trace():
    """Langfuse removed /api/public/traces on 2026-11-16."""
    spec = importlib.util.spec_from_file_location("trace_check_v2", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    client = _Pages(
        {"data": [{"traceId": "t1", "name": "a"}, {"traceId": "t2", "name": "b"}], "meta": {"cursor": "next"}},
        {"data": [{"traceId": "t1", "name": "c"}], "meta": {}},
    )

    traces = module._find_trace(client, "https://x.example.test", "session-1", wait=0)

    assert sorted(len(t["observations"]) for t in traces) == [1, 2]
    url, params = client.requests[0]
    assert url.endswith("/api/public/v2/observations")
    assert "session-1" in params["filter"] and "io" in params["fields"] and "metadata" in params["fields"]
    assert client.requests[1][1]["cursor"] == "next"


def test_platform_fields_are_ignored_but_our_payloads_are_not():
    spec = importlib.util.spec_from_file_location("trace_check_platform", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    span = {
        "projectId": "synthetic-public",
        "metadata": {
            "redacted": True,
            "type": "dict",
            "chars": 3,
            "thread_id": "t",
            "scope.attributes.public_key": "synthetic-public",
            "resourceAttributes.service.name": "s",
        },
        "input": '{"redacted": true}',
    }

    cleaned = module._without_platform_fields(span)

    assert "projectId" not in cleaned and module._is_masked(cleaned["metadata"])
    leaked = module._without_platform_fields({"metadata": {"note": "clinical text"}, "input": "clinical text"})
    assert not module._is_masked(leaked["metadata"]) and not module._is_masked(leaked["input"])
