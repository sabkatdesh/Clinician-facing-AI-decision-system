from app.retrieval.query_builder import build_query


def test_diagnosis_query_mentions_disease_and_diagnostic_terms():
    query = build_query("pneumonia", "diagnosis")
    assert "pneumonia symptoms signs clinical features diagnosis criteria" in query
    assert "pneumonia differential diagnosis" in query


def test_default_intent_is_diagnosis():
    assert build_query("pneumonia") == build_query("pneumonia", "diagnosis")


def test_treatment_query_mentions_management():
    query = build_query("pneumonia", "treatment")
    assert "pneumonia treatment management" in query
    assert "supportive care" in query


def test_unknown_intent_returns_the_disease_name_only():
    assert build_query("pneumonia", "prognosis") == "pneumonia"
