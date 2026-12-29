"""The card index embedder (ADR 0018): Titan by default, Cohere embed-v4 if CARD_EMBEDDING_MODEL_ID says so."""

import io
import json

import pytest
from botocore.exceptions import ClientError

from app.errors import EmbeddingError
from app.ingestion.budget import CostMeter
from app.knowledge import embeddings

SETTINGS = {"model_id": "us.cohere.embed-v4:0", "dimension": 2}


class Client:
    """Throttles `failures` times, then answers one synthetic vector per text."""

    def __init__(self, failures: int = 0, code: str = "ThrottlingException", size: int = 2):
        self.failures, self.code, self.size, self.bodies = failures, code, size, []

    def invoke_model(self, modelId, body):
        if self.failures:
            self.failures -= 1
            raise ClientError({"Error": {"Code": self.code, "Message": "no"}}, "InvokeModel")
        self.bodies.append(json.loads(body))
        vectors = [[1.0] * self.size for _ in self.bodies[-1]["texts"]]
        return {"body": io.BytesIO(json.dumps({"embeddings": {"float": vectors}}).encode())}


def test_documents_go_in_batches_and_queries_are_marked():
    client = Client()
    embedder = embeddings.CohereEmbedder(SETTINGS, client)
    assert len(embedder.embed_documents(["synthetic"] * 100)) == 100
    embedder.embed_query("synthetic")
    assert [(len(b["texts"]), b["input_type"]) for b in client.bodies] == [
        (96, "search_document"),
        (4, "search_document"),
        (1, "search_query"),
    ]


def test_batch_job_waits_out_throttling_without_paying_for_it(tmp_path, monkeypatch):
    waited: list[float] = []
    monkeypatch.setattr(embeddings.time, "sleep", waited.append)
    meter = CostMeter(tmp_path / "cost.jsonl", 1.0)
    embedder = embeddings.CohereEmbedder(SETTINGS, Client(failures=2), waits=(1, 1, 1), meter=meter)

    assert embedder.embed_query("synthetic cough " * 100) == [1.0, 1.0]
    assert len(waited) == 2
    assert meter.spent() == pytest.approx((1600 // 4) * 0.12 / 1e6)  # only the call that answered


def test_pipeline_fails_at_once_and_other_errors_are_not_retried(monkeypatch):
    monkeypatch.setattr(embeddings.time, "sleep", lambda _: pytest.fail("waited"))
    with pytest.raises(ClientError):
        embeddings.CohereEmbedder(SETTINGS, Client(1)).embed_query("x")
    with pytest.raises(ClientError):
        embeddings.CohereEmbedder(SETTINGS, Client(1, "ValidationException"), waits=(1,)).embed_query("x")


def test_wrong_size_and_empty_text_are_refused():
    with pytest.raises(EmbeddingError):
        embeddings.CohereEmbedder(SETTINGS, Client(size=3)).embed_query("x")
    with pytest.raises(EmbeddingError):
        embeddings.CohereEmbedder(SETTINGS, Client()).embed_query("  ")


@pytest.mark.parametrize(
    "configured, kind",
    [(None, embeddings.TitanEmbedder), ("us.cohere.embed-v4:0", embeddings.CohereEmbedder)],
)
def test_card_index_model_is_titan_unless_configured(monkeypatch, configured, kind):
    monkeypatch.setattr(embeddings, "build_client", lambda settings: object())
    monkeypatch.delenv("EMBEDDING_MODEL_ID", raising=False)
    monkeypatch.delenv("CARD_EMBEDDING_MODEL_ID", raising=False)
    if configured:
        monkeypatch.setenv("CARD_EMBEDDING_MODEL_ID", configured)
    assert isinstance(embeddings.card_embedder(), kind)
    assert isinstance(embeddings.card_embedder(patient=True), kind)
