"""S5: LLM output is parsed, repaired at most once, or rejected with a typed error."""

import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate

from app.errors import LLMOutputError
from app.llm.stage_rules import COT_RULES, RECOMMENDATION_RULES
from app.llm.structured import structured_chain
from app.schemas.clinical import AIIntegration1Output, SystemicExaminationCoT

SENTINEL = "SYNTHETIC-CLINICAL-SENTENCE"


class ScriptedModel:
    """Returns the scripted replies in order and remembers what it was asked."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.asked = []

    def invoke(self, value, config=None):
        self.asked.append(value)
        reply = self.replies.pop(0)
        return reply if isinstance(reply, AIMessage) else AIMessage(content=reply)


def _run(model, schema=AIIntegration1Output, rules=RECOMMENDATION_RULES, stage="stage_1b"):
    prompt = PromptTemplate.from_template("Case: {case}")
    return structured_chain(prompt, model, schema, stage=stage, **rules).invoke({"case": "synthetic"})


@pytest.fixture
def good(load_fixture):
    return json.dumps(load_fixture("ai_integration_valid"))


@pytest.mark.parametrize("wrap", ["```json\n{}\n```", "Here is the result:\n{}\nThank you."])
def test_fenced_or_prose_wrapped_json_needs_no_repair(good, wrap):
    model = ScriptedModel(wrap.replace("{}", good))
    assert _run(model).primary_recommendation.exam_types == ["RS"]
    assert len(model.asked) == 1


@pytest.mark.parametrize("bad", ["not json at all", "{}", "", "[1, 2, 3]"])
def test_unusable_reply_is_repaired_once_with_the_original_prompt(good, bad):
    model = ScriptedModel(bad, good)
    assert _run(model).alternative_2 is not None
    assert len(model.asked) == 2
    repair_messages = model.asked[1]
    assert "Case: synthetic" in repair_messages[0].content  # grounded in the same clinical input


def test_truncated_reply_is_not_silently_accepted(good):
    cut_off = AIMessage(content=good[: len(good) // 2], response_metadata={"stopReason": "max_tokens"})
    model = ScriptedModel(cut_off, good)
    _run(model)
    assert len(model.asked) == 2


def test_failed_repair_raises_typed_error_without_any_reply_text():
    model = ScriptedModel(SENTINEL, f'{{"clinical_summary": "{SENTINEL}"}}')
    with pytest.raises(LLMOutputError) as excinfo:
        _run(model)
    assert len(model.asked) == 2
    assert excinfo.value.stage == "stage_1b"
    assert SENTINEL not in str(excinfo.value) and SENTINEL not in repr(excinfo.value.__dict__)


def test_q4_list_conclusion_and_invented_metadata(load_fixture):
    data = load_fixture("exam_cot_q4_list_conclusion")
    for field in ("integration_id", "session_id", "ai_model", "created_at"):
        data.pop(field)  # E6: the model no longer has to invent these
    model = ScriptedModel(json.dumps(data))
    result = _run(model, SystemicExaminationCoT, COT_RULES, "stage_1c_ii")
    assert result.step_5_differential_narrowing.conclusion == ["pneumonia", "bronchiolitis"]
    assert result.integration_id and result.created_at
    assert len(model.asked) == 1


def test_diagnosis_given_as_an_object_is_flattened(load_fixture):
    data = load_fixture("exam_cot_valid")
    data["primary_diagnosis"] = {"diagnosis": "synthetic pneumonia", "confidence": 0.7}
    data["primary_diagnosis_confidence"] = None
    result = _run(ScriptedModel(json.dumps(data)), SystemicExaminationCoT, COT_RULES, "stage_1c_ii")
    assert result.primary_diagnosis == "synthetic pneumonia"
    assert result.primary_diagnosis_confidence == 0.7
