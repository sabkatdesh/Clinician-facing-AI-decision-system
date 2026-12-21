"""Structure checks of app/pipeline/graph.py through `ast`. The module is never imported (S8)."""

import ast
from pathlib import Path

GRAPH = Path(__file__).resolve().parents[2] / "app" / "pipeline" / "graph.py"

EXPECTED_NODES = {
    "stage_1a",
    "stage_1b",
    "hitl_approval_node",
    "hitl_exam_input_node",
    "stage_1c_i",
    "stage_1c_ii",
    "hitl_diagnosis_node",
    "rag_node",
    "crag_node",
    "hitl_crag_missing_node",
    "increment_crag_attempt",
    "hitl_crag_node",
}


def _tree() -> ast.Module:
    return ast.parse(GRAPH.read_text(encoding="utf-8"))


def _calls(tree: ast.AST):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def test_node_names_are_unchanged():
    names = {
        call.args[0].value
        for call in _calls(_tree())
        if isinstance(call.func, ast.Attribute)
        and call.func.attr == "add_node"
        and call.args
        and isinstance(call.args[0], ast.Constant)
    }
    assert names == EXPECTED_NODES


def test_every_app_stream_call_uses_a_traced_config():
    stream_calls = [
        c
        for c in _calls(_tree())
        if isinstance(c.func, ast.Attribute)
        and c.func.attr == "stream"
        and isinstance(c.func.value, ast.Name)
        and c.func.value.id == "app"
    ]
    assert len(stream_calls) == 6  # run_pipeline + 5 resume_after_*
    for call in stream_calls:
        config_arg = call.args[1]
        assert isinstance(config_arg, ast.Call) and getattr(config_arg.func, "id", "") == "_traced_config", (
            f"line {call.lineno}: app.stream must receive _traced_config(thread_id)"
        )


def test_graph_wires_tracing_through_run_config():
    source = GRAPH.read_text(encoding="utf-8")
    assert "from app.observability.tracing import" in source
    assert "def _traced_config(" in source
