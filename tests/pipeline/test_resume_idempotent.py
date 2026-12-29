"""S10: a redelivered task must not apply its answer to the next question."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver

import app.pipeline.graph as graph


@pytest.fixture
def paused_at_2(monkeypatch):
    saver = InMemorySaver()
    monkeypatch.setattr(graph, "get_checkpointer", lambda: saver)
    graph.get_app.cache_clear()
    config = {"configurable": {"thread_id": "t"}}
    graph.get_app().update_state(config, {"flow_version": graph.FLOW_VERSION}, as_node="hitl_approval_node")
    yield config
    graph.get_app.cache_clear()


def test_redelivered_answer_is_not_applied_twice(paused_at_2):
    app = graph.get_app()
    seen = app.get_state(paused_at_2).config["configurable"]["checkpoint_id"]

    graph._apply_answer(app, paused_at_2, {"systemic_examination_text": "first"}, seen)
    graph._apply_answer(app, paused_at_2, {"systemic_examination_text": "redelivered"}, seen)

    assert app.get_state(paused_at_2).values["systemic_examination_text"] == "first"
