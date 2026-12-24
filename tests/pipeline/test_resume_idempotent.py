"""S10: a redelivered task must not apply its answer to the next question."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver

import app.pipeline.graph as graph
from app.pipeline.crag import CRAGCoTStep, CRAGOutput

STEP = CRAGCoTStep(step_number=1, step_name="s", reasoning="r", conclusion="c", confidence=0.5)
NEEDS_DATA = CRAGOutput(
    attempt_number=1,
    **{name: STEP for name in CRAGOutput.model_fields if name.startswith("step_")},
    verdict="uncertain",
    confidence_score=0.5,
    retry_recommended=True,
    validated_primary_diagnosis="synthetic",
    final_diagnosis="synthetic",
    final_diagnosis_confidence=0.5,
    clinical_reasoning_summary="synthetic",
    requires_hitl=True,
)


@pytest.fixture
def paused_at_3b(monkeypatch):
    answers = []

    def fake_crag(state):
        answers.append(state.get("doctor_additional_data"))
        return {"crag_output": NEEDS_DATA, "crag_missing_data": [], "doctor_additional_data": None}

    saver = InMemorySaver()
    monkeypatch.setattr(graph, "get_checkpointer", lambda: saver)
    monkeypatch.setattr(graph.workflow.nodes["crag_node"].runnable, "func", fake_crag)
    graph.get_app.cache_clear()
    app = graph.get_app()
    config = {"configurable": {"thread_id": "thread-3b"}}
    app.update_state(config, {"crag_attempt": 1, "crag_history": []}, as_node="rag_node")
    for _ in app.stream(None, config):
        pass
    yield answers
    graph.get_app.cache_clear()


def test_redelivered_3b_answer_is_not_reused(paused_at_3b):
    first = graph.get_pipeline_state("thread-3b")
    assert first["paused_at"] == "hitl_3b_crag_missing_data"
    assert first["interrupt"]["type"] == "crag_missing_data"

    for _ in range(2):  # the second call is the redelivery of the same task
        state = graph.resume_after_crag_missing_data(
            "thread-3b", "first answer", expected_checkpoint_id=first["checkpoint_id"]
        )

    assert paused_at_3b == [None, "first answer"]  # the second question stays open
    assert state["paused_at"] == "hitl_3b_crag_missing_data"
    assert state["checkpoint_id"] != first["checkpoint_id"]
