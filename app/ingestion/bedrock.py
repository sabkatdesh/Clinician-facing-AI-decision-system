"""One paid model call for ingestion: reserve the cost, call Bedrock Converse, record the real cost."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from botocore.exceptions import ClientError

from app.ingestion.budget import CostMeter


def make_client(settings: dict) -> Any:
    from app.knowledge.embeddings import build_client

    return build_client(settings)


def converser(client: Any, meter: CostMeter) -> Callable[..., str]:
    def converse(model: str, system: str, text: str, max_tokens: int = 1200) -> str:
        ticket = meter.reserve(model, (len(system) + len(text)) // 2, max_tokens)
        try:
            reply = client.converse(
                modelId=model,
                system=[{"text": system}],
                messages=[{"role": "user", "content": [{"text": text}]}],
                inferenceConfig={"maxTokens": max_tokens, "temperature": 0},
            )
        except ClientError:
            meter.cancel(ticket)  # throttled or refused: not billed
            raise
        meter.record(ticket, reply["usage"]["inputTokens"], reply["usage"]["outputTokens"])
        return "".join(part.get("text", "") for part in reply["output"]["message"]["content"])

    return converse
