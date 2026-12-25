import io
import json

import boto3
import pytest
from botocore.response import StreamingBody
from botocore.stub import Stubber

from app import deadline
from app.config import embedding_settings
from app.errors import EmbeddingError, PipelineTimeout, is_transient
from app.knowledge.embeddings import TitanEmbedder, build_client


def _reply(payload: dict) -> dict:
    raw = json.dumps(payload).encode()
    return {"body": StreamingBody(io.BytesIO(raw), len(raw)), "contentType": "application/json"}


@pytest.fixture
def stubbed():
    client = boto3.client("bedrock-runtime", region_name="us-east-1")
    with Stubber(client) as stubber:
        yield TitanEmbedder(embedding_settings(), client=client), stubber


def test_request_and_order(stubbed):
    embedder, stubber = stubbed
    for text, value in (("first", 0.1), ("second", 0.2)):
        body = json.dumps({"inputText": text, "dimensions": 1024, "normalize": True})
        stubber.add_response(
            "invoke_model",
            _reply({"embedding": [value] * 1024, "inputTextTokenCount": 1}),
            {"modelId": "amazon.titan-embed-text-v2:0", "body": body},
        )
    vectors = embedder.embed_documents(["first", "second"])
    assert [v[0] for v in vectors] == [0.1, 0.2]
    stubber.assert_no_pending_responses()


@pytest.mark.parametrize("payload", [{}, {"embedding": [0.1] * 3}, {"embedding": "no"}])
def test_bad_reply(stubbed, payload):
    embedder, stubber = stubbed
    stubber.add_response("invoke_model", _reply(payload))
    with pytest.raises(EmbeddingError) as caught:
        embedder.embed_query("synthetic secret finding")
    assert "synthetic" not in str(caught.value)
    assert caught.value.code == "embedding_failed"


@pytest.mark.parametrize("text", ["", "   ", "x" * 50_001])
def test_bad_input_is_not_sent_or_cut(stubbed, text):
    embedder, _ = stubbed  # no response queued: a call would fail differently
    with pytest.raises(EmbeddingError):
        embedder.embed_query(text)


def test_throttling_stays_retryable(stubbed):
    embedder, stubber = stubbed
    stubber.add_client_error("invoke_model", service_error_code="ThrottlingException", http_status_code=429)
    with pytest.raises(Exception) as caught:
        embedder.embed_query("fever")
    assert is_transient(caught.value)


def test_deadline_is_checked_first(stubbed):
    embedder, _ = stubbed
    with deadline.task_deadline(-1), pytest.raises(PipelineTimeout):
        embedder.embed_query("fever")


def test_client_timeouts_and_attempts():
    config = build_client(embedding_settings()).meta.config
    assert (config.connect_timeout, config.read_timeout) == (10, 30)
    assert config.retries["total_max_attempts"] == 2


def test_settings_come_from_env(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL_ID", "some-model")
    assert embedding_settings()["model_id"] == "some-model"
    assert embedding_settings()["dimension"] == 1024
