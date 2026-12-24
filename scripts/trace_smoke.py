"""LIVE: produce a Langfuse trace so scripts/trace_check.py can audit it (M00 checks #4 and #5).

    .venv\\Scripts\\python.exe scripts\\trace_smoke.py --toy     # needs only the LANGFUSE_* keys
    .venv\\Scripts\\python.exe scripts\\trace_smoke.py           # the real graph (needs Supabase + an LLM)

--toy runs a small LangGraph with a fake LLM through the real `app.observability.tracing` and the real
Langfuse backend: nodes, two LLM calls, an interrupt, a resume, and a final node that fails on purpose. A
synthetic marker string sits in its input and in the error text, so trace_check.py can prove neither reaches
Langfuse. It calls no Azure/AWS/Supabase service.

The real mode drives app/pipeline/graph.py with empty session/patient IDs, so no Supabase *table* row is written
(every db.* call there is guarded by `if session_id:`); LangGraph checkpoint rows are deleted at the end. It makes
about 5 real LLM calls, and rag_node is expected to fail while Weaviate is dead (M02).

Then run: scripts/trace_check.py --session <thread id> [--marker <marker>]
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid
from typing import Optional, TypedDict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

CHIEF_COMPLAINT = (
    "Synthetic case, not a real patient. A 3-year-old child with fever for 2 days and a dry cough since yesterday. "
    "Mild fast breathing. Eating less but drinking. No vomiting or diarrhoea. Temperature 38.6 C, "
    "respiratory rate 42/min, heart rate 124/min, SpO2 96%."
)
EXAM_FINDINGS = (
    "Synthetic findings. RS: mild subcostal recession, fine crackles at the right base, no wheeze. "
    "CVS: normal heart sounds, no murmur. Abdomen soft, no organomegaly. Alert and playful."
)


# ── toy mode ──────────────────────────────────────────────────────


class ToyState(TypedDict):
    text: str
    answer: Optional[str]
    approved: Optional[bool]
    final: Optional[str]


def toy_text(marker: str) -> str:
    return f"Synthetic toy case {marker}: fever for two days, dry cough."


def build_toy_graph(marker: str):
    """stage_a (LLM) -> hitl (interrupt) -> stage_b (LLM) -> stage_c (fails, with the marker in its message)."""
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    from langchain_core.prompts import PromptTemplate
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import interrupt

    llm = FakeListChatModel(responses=["first answer", "second answer"])
    prompt = PromptTemplate.from_template("Summarize: {text}")

    def stage_a(state: ToyState) -> dict:
        return {"answer": (prompt | llm).invoke({"text": state["text"]}).content}

    def hitl(state: ToyState) -> dict:
        if state.get("approved") is None:
            interrupt({"type": "approval", "summary": state["text"]})
        return {}

    def stage_b(state: ToyState) -> dict:
        return {"final": (prompt | llm).invoke({"text": state["answer"]}).content}

    def stage_c(state: ToyState) -> dict:
        raise ValueError(f"synthetic parse failure, model said: {marker}")

    graph = StateGraph(ToyState)
    for name, fn in (("stage_a", stage_a), ("hitl", hitl), ("stage_b", stage_b), ("stage_c", stage_c)):
        graph.add_node(name, fn)
    graph.add_edge(START, "stage_a")
    graph.add_edge("stage_a", "hitl")
    graph.add_edge("hitl", "stage_b")
    graph.add_edge("stage_b", "stage_c")
    graph.add_edge("stage_c", END)
    return graph.compile(checkpointer=MemorySaver())


def run_toy(thread_id: str, marker: str, config_factory) -> dict:
    """Run the toy graph through an interrupt and a resume. `config_factory(thread_id)` builds each stream config."""
    graph = build_toy_graph(marker)
    base = {"configurable": {"thread_id": thread_id}}
    initial = {"text": toy_text(marker), "answer": None, "approved": None, "final": None}
    for _ in graph.stream(initial, config_factory(thread_id)):
        pass
    paused_at = tuple(graph.get_state(base).next)
    graph.update_state(base, {"approved": True})
    error_type = None
    try:
        for _ in graph.stream(None, config_factory(thread_id)):
            pass
    except Exception as exc:  # noqa: BLE001 - the last node fails on purpose
        error_type = type(exc).__name__
    return {"paused_at": paused_at, "error_type": error_type, "final": graph.get_state(base).values.get("final")}


def main_toy() -> int:
    from app.observability import tracing

    if "callbacks" not in tracing.run_config("probe"):
        print("FAIL  tracing is OFF: set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY (and LANGFUSE_HOST) in .env")
        return 2
    thread_id = f"m00-toy-{uuid.uuid4()}"
    marker = f"TOYPHI-{uuid.uuid4().hex[:10]}"
    result = run_toy(thread_id, marker, tracing.run_config)
    tracing.flush()
    print(f"session id : {thread_id}")
    print(f"marker     : {marker}   (synthetic; must NOT appear in the trace)")
    print(
        f"result     : paused at {result['paused_at']}, then {result['error_type']} on purpose, final={result['final']!r}"
    )
    ok = result["paused_at"] == ("hitl",) and result["error_type"] == "ValueError"
    print(f"\nNext: scripts/trace_check.py --session {thread_id} --marker {marker}")
    return 0 if ok else 1


# ── real graph mode ───────────────────────────────────────────────


def main_real() -> int:
    from app.observability import tracing
    from app.pipeline import graph

    thread_id = f"m00-smoke-{uuid.uuid4()}"
    print(f"thread / langfuse session id: {thread_id}")
    steps = [
        ("run_pipeline            ", lambda: graph.run_pipeline(thread_id, CHIEF_COMPLAINT)),
        ("resume: approve exams   ", lambda: graph.resume_after_approval(thread_id, True)),
        ("resume: exam findings   ", lambda: graph.resume_after_exam_input(thread_id, EXAM_FINDINGS)),
        ("resume: approve diagnosis", lambda: graph.resume_after_diagnosis_approval(thread_id, True, "")),
    ]
    reached = 0
    try:
        for label, step in steps:
            try:
                state = step()
                reached += 1
                print(f"ok    {label} -> {state.get('status')} / paused_at={state.get('paused_at')}")
            except Exception as exc:  # noqa: BLE001
                print(f"FAIL  {label} -> {type(exc).__name__}")
                break
    finally:
        tracing.flush()
        try:
            graph.get_checkpointer().delete_thread(thread_id)
            print("checkpoint rows for this thread deleted")
        except Exception as exc:  # noqa: BLE001
            print(f"could not delete checkpoint rows ({type(exc).__name__}); thread id: {thread_id}")

    expected_failure = reached == 3
    print(
        f"\n{reached}/4 steps completed."
        + (" The 4th (rag_node) is expected to fail while Weaviate is dead." if expected_failure else "")
    )
    return 0 if reached >= 3 else 1


def main(argv=None, load_env: bool = True) -> int:
    parser = argparse.ArgumentParser(description="Produce a Langfuse trace for scripts/trace_check.py.")
    parser.add_argument("--toy", action="store_true", help="fake-LLM graph; needs only the LANGFUSE_* keys")
    args = parser.parse_args(argv)
    if load_env:
        from dotenv import load_dotenv

        load_dotenv()
    return main_toy() if args.toy else main_real()


if __name__ == "__main__":
    sys.exit(main())
