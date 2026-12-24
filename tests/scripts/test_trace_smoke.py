import importlib.util
import json
import sys
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
MARKER = "TOYPHI-synthetic1234"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_under_test", SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


smoke = _load("trace_smoke")
check = _load("trace_check")


class Recorder(BaseCallbackHandler):
    def __init__(self):
        self.nodes = []
        self.errors = []

    def on_chain_start(self, serialized, inputs, **kwargs):
        node = (kwargs.get("metadata") or {}).get("langgraph_node")
        if node and kwargs.get("name") == node:
            self.nodes.append(node)

    def on_chain_error(self, error, **kwargs):
        self.errors.append(type(error).__name__)


# ── toy run ───────────────────────────────────────────────────────


def test_toy_run_pauses_resumes_and_ends_with_a_marked_error():
    recorder = Recorder()

    def config_factory(thread_id):
        return {"configurable": {"thread_id": thread_id}, "callbacks": [recorder]}

    result = smoke.run_toy("toy-1", MARKER, config_factory)
    assert result["paused_at"] == ("hitl",)
    assert result["final"] == "second answer"
    assert result["error_type"] == "ValueError"
    assert recorder.nodes == ["stage_a", "hitl", "hitl", "stage_b", "stage_c"]
    assert "ValueError" in recorder.errors


def test_toy_run_result_never_contains_the_marker():
    result = smoke.run_toy("toy-2", MARKER, lambda tid: {"configurable": {"thread_id": tid}})
    assert MARKER not in json.dumps(result, default=str)


def test_toy_marker_really_is_in_the_input_and_the_error_text():
    """The marker must be present in what the toy graph handles, or the trace audit proves nothing."""
    graph = smoke.build_toy_graph(MARKER)
    config = {"configurable": {"thread_id": "toy-3"}}
    seen = []
    for event in graph.stream(
        {"text": smoke.toy_text(MARKER), "answer": None, "approved": None, "final": None}, config
    ):
        seen.append(json.dumps(event, default=str))
    assert any(MARKER in chunk for chunk in seen) or MARKER in smoke.toy_text(MARKER)
    graph.update_state(config, {"approved": True})
    try:
        for _ in graph.stream(None, config):
            pass
    except ValueError as exc:
        assert MARKER in str(exc)
    else:
        raise AssertionError("stage_c must raise")


def test_main_refuses_to_run_without_langfuse_keys(capsys):
    code = smoke.main(["--toy"], load_env=False)
    assert code == 2
    assert "tracing is OFF" in capsys.readouterr().out


# ── trace_check helpers ───────────────────────────────────────────


def test_masked_payloads_are_recognised():
    assert check._is_masked(None)
    assert check._is_masked({"redacted": True, "type": "dict", "chars": 12})
    assert check._is_masked(json.dumps({"redacted": True, "type": "str", "chars": 3}))
    assert check._is_masked("")


def test_unmasked_payloads_are_flagged():
    assert not check._is_masked({"text": "fever for two days"})
    assert not check._is_masked("fever for two days")
    assert not check._is_masked(json.dumps({"messages": ["hello"]}))


def test_marker_search_finds_it_anywhere_in_the_trace():
    trace = {"observations": [{"name": "x", "statusMessage": f"failed {MARKER}"}]}
    assert check.count_marker(trace, MARKER) == 1
    assert check.count_marker({"observations": []}, MARKER) == 0
