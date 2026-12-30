"""S5: LLM output is parsed, repaired at most once, or rejected with a typed error."""

import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate
from pydantic import ValidationError

from app.errors import LLMOutputError
from app.llm.stage_rules import RECOMMENDATION_RULES
from app.llm.structured import structured_chain
from app.schemas.clinical import AIIntegration1Output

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


class MalformedClient(ScriptedModel):
    """A client that fails inside invoke, as langchain_aws does on a null text or token count (E19)."""

    def invoke(self, value, config=None):
        self.asked.append(value)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return AIMessage(content=reply)


def _malformed():
    try:
        AIMessage.model_validate({"content": None})
    except ValidationError as exc:
        return exc


@pytest.mark.parametrize("error", [_malformed(), TypeError("synthetic")])
def test_malformed_client_reply(good, error):
    model = MalformedClient(error, good)
    assert _run(model).alternative_2 is not None
    assert len(model.asked) == 2

    with pytest.raises(LLMOutputError):
        _run(MalformedClient(error, error))
