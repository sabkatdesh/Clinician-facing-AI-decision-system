"""The one embedding interface (ADR 0014). Model and dimension come from config; built on first use."""

from __future__ import annotations

import functools
import json
import logging
import time
from collections.abc import Sequence
from typing import Any, Protocol

from app import deadline
from app.config import card_embedding_settings, embedding_settings
from app.errors import EmbeddingError

logger = logging.getLogger(__name__)

MAX_CHARS = 50_000  # Titan V2 limit. Longer text is refused, never cut.


class Embedder(Protocol):
    model_id: str
    dimension: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def build_client(settings: dict) -> Any:
    import boto3
    from botocore.config import Config

    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    return session.client(
        "bedrock-runtime",
        config=Config(
            connect_timeout=settings["connect_timeout"],
            read_timeout=settings["read_timeout"],
            retries={"total_max_attempts": settings["max_attempts"], "mode": "standard"},
        ),
    )


class TitanEmbedder:
    def __init__(self, settings: dict, client: Any = None):
        self.model_id: str = settings["model_id"]
        self.dimension: int = settings["dimension"]
        self._settings = settings
        self._client = client or build_client(settings)

    def embed_query(self, text: str) -> list[float]:
        if not text.strip() or len(text) > MAX_CHARS:
            raise EmbeddingError(f"text of {len(text)} characters cannot be embedded")
        deadline.check()
        body = json.dumps({"inputText": text, "dimensions": self.dimension, "normalize": True})
        response = self._client.invoke_model(modelId=self.model_id, body=body)
        try:
            payload = json.loads(response["body"].read())
            vector = [float(v) for v in payload["embedding"]]
        except (KeyError, TypeError, ValueError):
            raise EmbeddingError("the embedding reply could not be read") from None
        if len(vector) != self.dimension:
            raise EmbeddingError(f"expected {self.dimension} dimensions, got {len(vector)}")
        self._record_usage(payload.get("inputTextTokenCount", 0))
        return vector

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Titan takes one text per request. Bulk concurrency belongs to ingestion (M03)."""
        return [self.embed_query(text) for text in texts]

    def _record_usage(self, tokens: int) -> None:
        if not self._settings.get("usage_log"):
            return
        row = {"ts": time.time(), "model": self.model_id, "input_tokens": tokens, "output_tokens": 0}
        try:
            with open(self._settings["usage_log"], "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
        except OSError as exc:
            logger.warning("could not write the usage log (%s)", type(exc).__name__)


class PatientEmbedder(TitanEmbedder):
    """For offline jobs (index build, eval): wait out throttling instead of failing fast as the pipeline does."""

    WAITS = (2, 5, 10, 20, 30, *(60,) * 15)  # seconds

    def embed_query(self, text: str) -> list[float]:
        from botocore.exceptions import ClientError, ConnectionError, HTTPClientError

        for wait in self.WAITS:
            try:
                return super().embed_query(text)
            except (ConnectionError, HTTPClientError) as exc:  # a read timeout is one of these
                logger.warning("embedding call failed (%s), waiting %ss", type(exc).__name__, wait)
                time.sleep(wait)
            except ClientError as exc:
                if exc.response.get("Error", {}).get("Code") != "ThrottlingException":
                    raise
                logger.warning("embedding throttled, waiting %ss", wait)
                time.sleep(wait)
        return super().embed_query(text)


def pipeline_card_embedder() -> Embedder:
    """The card index's embedder inside a case: short waits on throttling (R24), each attempt checks the deadline."""
    embedder = card_embedder()
    if isinstance(embedder, TitanEmbedder):
        embedder = PatientEmbedder(card_embedding_settings() | {"max_attempts": 1})
        embedder.WAITS = (1, 2, 4, 8)
    return embedder


def batch_embedder() -> PatientEmbedder:
    return PatientEmbedder(embedding_settings() | {"max_attempts": 3})


class CohereEmbedder:
    """Cohere embed-v4 on Bedrock, an option for the card index (ADR 0018). Documents and queries are embedded differently."""

    BATCH = 96

    def __init__(self, settings: dict, client: Any = None, *, waits: Sequence[float] = (), meter: Any = None):
        self.model_id: str = settings["model_id"]
        self.dimension: int = settings["dimension"]
        self._client = client or build_client(settings)
        self._waits = tuple(waits)  # throttling: none in the pipeline, long ones in offline jobs
        self._meter = meter

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "search_query")[0]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        steps = range(0, len(texts), self.BATCH)
        return [v for i in steps for v in self._embed(list(texts[i : i + self.BATCH]), "search_document")]

    def _embed(self, texts: list[str], kind: str) -> list[list[float]]:
        from botocore.exceptions import ClientError

        if any(not t.strip() or len(t) > MAX_CHARS for t in texts):
            raise EmbeddingError("an empty or over-long text cannot be embedded")
        deadline.check()
        body = json.dumps(
            {"texts": texts, "input_type": kind, "embedding_types": ["float"], "output_dimension": self.dimension}
        )
        characters = sum(len(t) for t in texts)  # the reply has no token count: about 4 characters a token
        ticket = self._meter.reserve(self.model_id, characters // 2, 0) if self._meter else None
        try:
            response = self._invoke(body)
        except ClientError:
            if ticket:
                self._meter.cancel(ticket)  # refused by the service: nothing was billed
            raise
        if ticket:
            self._meter.record(ticket, characters // 4, 0)
        try:
            vectors = [[float(v) for v in row] for row in json.loads(response["body"].read())["embeddings"]["float"]]
        except (KeyError, TypeError, ValueError):
            raise EmbeddingError("the embedding reply could not be read") from None
        if len(vectors) != len(texts) or any(len(v) != self.dimension for v in vectors):
            raise EmbeddingError(f"expected {len(texts)} vectors of {self.dimension} dimensions")
        return vectors

    def _invoke(self, body: str) -> Any:
        from botocore.exceptions import ClientError

        for wait in self._waits:
            try:
                return self._client.invoke_model(modelId=self.model_id, body=body)
            except ClientError as exc:
                if exc.response.get("Error", {}).get("Code") != "ThrottlingException":
                    raise
                logger.warning("embedding throttled, waiting %ss", wait)
                time.sleep(wait)
        return self._client.invoke_model(modelId=self.model_id, body=body)


def card_embedder(*, patient: bool = False, meter: Any = None) -> Embedder:
    """The card index's embedder. `patient`: offline jobs wait out throttling instead of failing fast.

    `meter` counts Cohere calls here; an eval run already reserves its Titan tokens as a whole.
    """
    settings = card_embedding_settings() | {"max_attempts": 3 if patient else 1}
    if "cohere." in settings["model_id"]:
        return CohereEmbedder(settings, waits=PatientEmbedder.WAITS if patient else (), meter=meter)
    return (PatientEmbedder if patient else TitanEmbedder)(settings)


@functools.lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    return TitanEmbedder(embedding_settings())
