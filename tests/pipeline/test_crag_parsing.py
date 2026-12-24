"""S12: CRAG accepts the same list/dict conclusions that Q4 was about, and nested top-level fields."""

import json

from langchain_core.messages import AIMessage

from app.pipeline import crag

STEPS = (
    "step_1_summarize_rag",
    "step_2_match_primary",
    "step_3_match_alternatives",
    "step_4_gap_analysis",
    "step_5_weigh_evidence",
    "step_6_final_decision",
)
INPUTS = {name: "synthetic" for name in crag.crag_prompt.input_variables} | {"attempt_number": 2}


def _payload(conclusion):
    step = {"step_number": 1, "step_name": "s", "reasoning": "r", "conclusion": conclusion, "confidence": 0.5}
    return {name: dict(step) for name in STEPS} | {
        "verdict": "uncertain",
        "confidence_score": 0.5,
        "retry_recommended": False,
        "validated_primary_diagnosis": "synthetic",
        "final_diagnosis": "synthetic",
        "final_diagnosis_confidence": 0.5,
        "clinical_reasoning_summary": "synthetic",
        "requires_hitl": True,
    }


class OneReply:
    def __init__(self, payload):
        self.payload = payload

    def invoke(self, value, config=None):
        return AIMessage(content=json.dumps(self.payload))


def test_list_conclusion_parses():
    result = crag.build_crag_chain(OneReply(_payload(["a", "b"]))).invoke(INPUTS)
    assert result.step_1_summarize_rag.conclusion == "a; b"
    assert result.attempt_number == 2  # taken from the pipeline, not from the model
