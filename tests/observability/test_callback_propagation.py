"""Proves the design assumption behind tracing without importing app/pipeline/graph.py (S8).

graph.py nodes call chains such as `(prompt | LLM).invoke({...})` with NO config. Tracing only works
if callbacks given to `app.stream(..., config)` reach those inner calls, including after an interrupt
and a resume with `update_state` + `stream(None, config)`. A toy graph with the same shape checks it.
"""

from typing import Optional, TypedDict

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.prompts import PromptTemplate
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt


class Recorder(BaseCallbackHandler):
    def __init__(self):
        self.nodes: list[str] = []
        self.llm_calls = 0

    def on_chain_start(self, serialized, inputs, **kwargs):
        node = (kwargs.get("metadata") or {}).get("langgraph_node")
        if node and kwargs.get("name") == node:
            self.nodes.append(node)

    def on_chat_model_start(self, serialized, messages, **kwargs):
        self.llm_calls += 1

    def on_llm_start(self, serialized, prompts, **kwargs):
        self.llm_calls += 1


class State(TypedDict):
    text: str
    answer: Optional[str]
    approved: Optional[bool]
    final: Optional[str]


def _build_graph():
    llm = FakeListChatModel(responses=["first answer", "second answer"])
    prompt = PromptTemplate.from_template("Summarize: {text}")

    def stage_a(state: State) -> dict:
        return {"answer": (prompt | llm).invoke({"text": state["text"]}).content}  # no config passed

    def hitl(state: State) -> dict:
        if state.get("approved") is not None:
            return {}
        interrupt({"type": "approval"})
        return {}

    def stage_b(state: State) -> dict:
        return {"final": (prompt | llm).invoke({"text": state["answer"]}).content}

    graph = StateGraph(State)
    graph.add_node("stage_a", stage_a)
    graph.add_node("hitl", hitl)
    graph.add_node("stage_b", stage_b)
    graph.add_edge(START, "stage_a")
    graph.add_edge("stage_a", "hitl")
    graph.add_edge("hitl", "stage_b")
    graph.add_edge("stage_b", END)
    return graph.compile(checkpointer=MemorySaver())


def test_callbacks_reach_every_node_and_llm_call_across_an_interrupt_and_resume():
    app = _build_graph()
    recorder = Recorder()
    config = {"configurable": {"thread_id": "toy-1"}, "callbacks": [recorder]}

    for _ in app.stream({"text": "synthetic", "answer": None, "approved": None, "final": None}, config):
        pass
    assert recorder.nodes == ["stage_a", "hitl"]
    assert recorder.llm_calls == 1
    assert app.get_state(config).next == ("hitl",)

    app.update_state(config, {"approved": True})
    for _ in app.stream(None, config):
        pass
    assert recorder.nodes == ["stage_a", "hitl", "hitl", "stage_b"]
    assert recorder.llm_calls == 2
    assert app.get_state(config).values["final"] == "second answer"
