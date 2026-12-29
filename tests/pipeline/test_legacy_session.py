"""A thread started on the graph before M06 can be read, never resumed or closed."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver

import app.pipeline.graph as graph
from app.errors import LegacySession


@pytest.fixture
def legacy(monkeypatch):
    saver = InMemorySaver()
    monkeypatch.setattr(graph, "get_checkpointer", lambda: saver)
    graph.get_app.cache_clear()
    config = {"configurable": {"thread_id": "old"}}
    graph.get_app().update_state(config, {"chief_complain": "synthetic"}, as_node="stage_1b")  # no flow_version
    yield config
    graph.get_app.cache_clear()


def test_not_resumed(legacy):
    before = graph.get_app().get_state(legacy).config["configurable"]["checkpoint_id"]
    state = graph.get_pipeline_state("old")

    assert state["legacy"] and state["paused_at"] is None
    with pytest.raises(LegacySession):
        graph.resume_after_approval("old", approved=True)
    with pytest.raises(LegacySession):
        graph.run_pipeline("old", "synthetic")
    assert graph.get_app().get_state(legacy).config["configurable"]["checkpoint_id"] == before


def test_not_closed(legacy, backend, client):
    backend.graph = graph.get_pipeline_state("old")
    body = {"resume_type": "hitl_1_recommendation_approval", "payload": {"approved": True}}
    backend.session.update(paused_at="hitl_1_recommendation_approval")

    response = client.post("/pipeline/resume/thread-1", json=body)

    assert response.status_code == 409 and "older version" in response.json()["detail"]
    assert backend.session["status"] == "paused_hitl" and backend.enqueued == []
    seen = client.get("/pipeline/state/thread-1").json()
    assert seen["legacy"] and seen["paused_at"] is None
