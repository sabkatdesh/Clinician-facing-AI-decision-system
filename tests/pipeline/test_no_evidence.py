"""M02: with no knowledge-base source, code marks the result unverified (never the model's job)."""

from app.pipeline.crag import NO_SOURCE_WARNING, apply_evidence_rule
from tests.pipeline.test_resume_idempotent import NEEDS_DATA

CONFIRMED = NEEDS_DATA.model_copy(update={"verdict": "confirmed", "retry_recommended": False})
FOUND = {"primary_results": [{"content": "synthetic"}]}
NOTHING = {"primary_results": [], "alt1_results": [{"content": "synthetic"}]}


def test_confirmed_becomes_uncertain_and_warned():
    result = apply_evidence_rule(CONFIRMED, NOTHING)
    assert result.verdict == "uncertain"
    assert result.clinical_reasoning_summary == f"{NO_SOURCE_WARNING} synthetic"
    assert result.retry_recommended is False  # routing is unchanged
    assert apply_evidence_rule(result, NOTHING) == result  # safe to apply twice


def test_other_verdicts_keep_their_value_but_are_warned():
    result = apply_evidence_rule(CONFIRMED.model_copy(update={"verdict": "incorrect"}), None)
    assert result.verdict == "incorrect"
    assert result.clinical_reasoning_summary.startswith(NO_SOURCE_WARNING)


def test_with_evidence_nothing_changes():
    assert apply_evidence_rule(CONFIRMED, FOUND) is CONFIRMED
