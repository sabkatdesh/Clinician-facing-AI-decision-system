import pytest


@pytest.mark.live
def test_titan_returns_1024_floats():
    from dotenv import dotenv_values

    from app.config import embedding_settings
    from app.knowledge.embeddings import TitanEmbedder

    values = dotenv_values(".env")
    settings = embedding_settings() | {
        "profile": values.get("AWS_PROFILE") or None,
        "region": values.get("AWS_REGION") or "us-east-1",
    }
    vector = TitanEmbedder(settings).embed_query("fever and cough in a child")
    assert len(vector) == 1024
    assert all(isinstance(v, float) for v in vector)
