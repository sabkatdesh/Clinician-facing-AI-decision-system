"""The rerank model call: Bedrock Converse, temperature 0, a pinned model (not BEDROCK_MODEL_ID)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app import deadline
from app.config import llm_settings, rerank_model_id
from app.llm.clients import record_usage

MAX_TOKENS = 3000  # gpt-oss spends part of this on reasoning


def completer(client: Any = None, model_id: str | None = None) -> Callable[[str, str], str]:
    model = model_id or rerank_model_id()
    if client is None:
        from app.knowledge.embeddings import build_client

        client = build_client(llm_settings())

    def complete(system: str, text: str) -> str:
        deadline.check()
        reply = client.converse(
            modelId=model,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": text}]}],
            inferenceConfig={"maxTokens": MAX_TOKENS, "temperature": 0},
        )
        usage = reply.get("usage") or {}
        record_usage(model, usage.get("inputTokens", 0), usage.get("outputTokens", 0))
        return "".join(part.get("text", "") for part in reply["output"]["message"]["content"])

    return complete
