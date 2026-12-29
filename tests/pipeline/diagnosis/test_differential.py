"""The model sees findings and card claims, never a dose, and returns ids (M06a). Synthetic, fake model."""

import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app import deadline
from app.errors import LLMOutputError, PipelineTimeout
from app.pipeline.diagnosis import differential
from tests.pipeline.diagnosis.conftest import CARDS

FINDINGS = {
    "age_months": 20, "sex": "M", "complaint": "cough", "vitals": {},
    "items": [{"id": "f1", "text": "blue rash", "status": "present", "origin": "exam"},
              {"id": "f2", "text": "green spots", "status": "absent", "origin": "exam"}],
}  # fmt: skip
RETRIEVAL = {"status": "ok", "candidates": [{"slug": s, "name": s} for s in CARDS]}
REPLY = {"ranked": [{"slug": "fooitis", "links": [{"finding_id": "f1", "claim_id": "c1", "relation": "supports"}]}]}


def model(replies, seen=None):
    def invoke(value):
        if seen is not None:
            seen.append(value.to_string())
        reply = replies.pop(0) if len(replies) > 1 else replies[0]
        return AIMessage(content=reply if isinstance(reply, str) else json.dumps(reply))

    return RunnableLambda(invoke)


def test_prompt_has_no_doses():
    seen = []
    differential.sample(FINDINGS, CARDS, RETRIEVAL, n=1, llm=model([REPLY], seen))
    assert "synthomycin" not in seen[0] and "7 mg/kg" not in seen[0]
    assert "f1 [present] blue rash" in seen[0] and "f2 [absent] green spots" in seen[0]
    assert "the child does not have it" in seen[0]  # an absent finding may be worded as a negative
    assert "[c1] blue rash" in seen[0] and "Barrel fever" not in seen[0]  # differentials are names, not evidence


def test_n_samples():
    assert len(differential.sample(FINDINGS, CARDS, RETRIEVAL, n=5, llm=model([REPLY]))) == 5


def test_long_and_bad_replies_are_trimmed():
    bad = {
        "ranked": [
            {"slug": s, "links": [{"finding_id": "f1", "claim_id": "c1", "relation": "maybe"}]} for s in "abcdefg"
        ],
        "outside_kb": [{"name": n} for n in "vwxyz"],
    }
    reply = differential.sample(FINDINGS, CARDS, RETRIEVAL, n=1, llm=model([bad]))[0]
    assert len(reply["ranked"]) == 5 and len(reply["outside_kb"]) == 3 and reply["ranked"][0]["links"] == []


def test_majority_needed():
    calls = []

    def invoke(value):
        calls.append(1)
        if len(calls) > 2:
            return AIMessage(content="not json")
        return AIMessage(content=json.dumps(REPLY))

    with pytest.raises(LLMOutputError):
        differential.sample(FINDINGS, CARDS, RETRIEVAL, n=5, llm=RunnableLambda(invoke))


def test_deadline_reaches_the_sample_threads():
    def invoke(value):
        deadline.check()  # what the real client does before each call
        return AIMessage(content=json.dumps(REPLY))

    with pytest.raises(PipelineTimeout), deadline.task_deadline(-1):
        differential.sample(FINDINGS, CARDS, RETRIEVAL, n=3, llm=RunnableLambda(invoke))
