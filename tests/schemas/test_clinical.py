import pytest
from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser

from app.schemas.clinical import AIIntegration1Output, SystemicExaminationCoT


def test_valid_fixtures_parse(load_fixture):
    assert AIIntegration1Output(**load_fixture("ai_integration_valid")).step_1.step_number == 1
    assert SystemicExaminationCoT(**load_fixture("exam_cot_valid")).primary_diagnosis


def test_q4_list_conclusion_now_parses(load_fixture):
    """Q4: a list conclusion in step 5. CoTStep.conclusion accepts str | list | dict today."""
    output = SystemicExaminationCoT(**load_fixture("exam_cot_q4_list_conclusion"))
    assert output.step_5_differential_narrowing.conclusion == ["pneumonia", "bronchiolitis"]


def test_exam_cot_requires_metadata_fields_the_llm_must_invent():
    """E6: these four fields have no default, so the LLM has to make them up."""
    with pytest.raises(Exception) as excinfo:
        SystemicExaminationCoT()
    message = str(excinfo.value)
    for field in ("integration_id", "session_id", "ai_model", "created_at"):
        assert field in message


@pytest.mark.parametrize("bad_output", ["", "not json at all", "[1, 2, 3]"])
def test_malformed_llm_output_raises_today(bad_output):
    """S5: there is no repair or fallback yet. M01 changes this test when it adds one."""
    parser = PydanticOutputParser(pydantic_object=AIIntegration1Output)
    with pytest.raises(OutputParserException):
        parser.parse(bad_output)


def test_truncated_json_is_partially_parsed_by_langchain():
    """LangChain's parser repairs truncated JSON itself, so a cut-off answer does not raise."""
    parser = PydanticOutputParser(pydantic_object=AIIntegration1Output)
    output = parser.parse('{"step_1": {"step_number": 1')
    assert output.step_1.step_number == 1
    assert output.step_2 is None


def test_empty_object_parses_to_all_none_and_only_the_validator_catches_it():
    """Every field is Optional, so `{}` is schema-valid. validate_ai_integration_output is the safety net."""
    from app.validation.validators import validate_ai_integration_output

    output = PydanticOutputParser(pydantic_object=AIIntegration1Output).parse("{}")
    ok, errors = validate_ai_integration_output(output)
    assert ok is False
    assert len(errors) >= 6
