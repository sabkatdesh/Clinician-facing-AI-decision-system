"""Structure checks of app/pipeline/graph.py through `ast`. The module is never imported (S8)."""

import ast
from pathlib import Path

GRAPH = Path(__file__).resolve().parents[2] / "app" / "pipeline" / "graph.py"

ORDER = [
    "stage_1a",
    "stage_1b",
    "hitl_approval_node",
    "hitl_exam_input_node",
    "findings_node",
    "candidate_node",
    "differential_node",
    "verify_node",
    "confidence_node",
    "hitl_diagnosis_node",
]
LOOP = "hitl_missing_data_node"  # asks, then sends the case back to findings_node


def _tree() -> ast.Module:
    return ast.parse(GRAPH.read_text(encoding="utf-8"))


def _calls(tree: ast.AST):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def _edges() -> list[tuple[str, str]]:
    return [
        tuple(a.value if isinstance(a, ast.Constant) else a.id for a in call.args)
        for call in _calls(_tree())
        if isinstance(call.func, ast.Attribute) and call.func.attr == "add_edge"
    ]


def _routes() -> dict[str, set[str]]:
    return {
        call.args[0].value: {a.value for a in call.args[2].elts}
        for call in _calls(_tree())
        if isinstance(call.func, ast.Attribute) and call.func.attr == "add_conditional_edges"
    }


def test_order():
    straight = list(zip(["START", *ORDER], [*ORDER, "END"], strict=True))
    straight.remove(("confidence_node", "hitl_diagnosis_node"))

    loop = (LOOP, "findings_node")
    assert [e for e in _edges() if e != loop] == straight and loop in _edges()
    assert _routes() == {"confidence_node": {LOOP, "hitl_diagnosis_node"}}


def test_node_names():
    names = {
        call.args[0].value
        for call in _calls(_tree())
        if isinstance(call.func, ast.Attribute)
        and call.func.attr == "add_node"
        and call.args
        and isinstance(call.args[0], ast.Constant)
    }
    assert names == {*ORDER, LOOP}


def test_every_app_stream_call_uses_a_traced_config():
    stream_calls = [
        c
        for c in _calls(_tree())
        if isinstance(c.func, ast.Attribute)
        and c.func.attr == "stream"
        and isinstance(c.func.value, ast.Name)
        and c.func.value.id == "app"
    ]
    assert len(stream_calls) == 5  # run_pipeline + 4 resume_after_*
    for call in stream_calls:
        config_arg = call.args[1]
        assert isinstance(config_arg, ast.Call) and getattr(config_arg.func, "id", "") == "_traced_config", (
            f"line {call.lineno}: app.stream must receive _traced_config(thread_id)"
        )


def test_graph_wires_tracing_through_run_config():
    source = GRAPH.read_text(encoding="utf-8")
    assert "from app.observability.tracing import" in source
    assert "def _traced_config(" in source
