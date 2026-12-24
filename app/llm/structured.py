"""Turn an LLM reply into a validated schema object (S5).

1. Take the JSON out of the reply (fences and prose are ignored) and apply the stage's normalizer.
2. Validate the schema, plus the fields the next node needs.
3. If that fails, ask the model once more, with the original prompt so the answer stays grounded in the same data.
4. If it still fails, raise LLMOutputError. Reply text is never put into an error or a log.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig, RunnableLambda
from pydantic import BaseModel, ValidationError

from app.errors import LLMOutputError

logger = logging.getLogger(__name__)

Normalizer = Callable[[dict, dict], dict]  # (reply data, chain inputs) -> data
Requirement = Callable[[BaseModel], list[str]]  # object -> names of missing fields


def extract_json(text: str) -> dict:
    """The first JSON object in `text`."""
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            value, _ = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
            continue
        if isinstance(value, dict):
            return value
        break
    raise ValueError("no JSON object in the reply")


def _text_of(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, list):  # Bedrock may return content blocks
        return "".join(block.get("text", "") for block in content if isinstance(block, dict))
    return str(content or "")


def _describe(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        fields = {".".join(str(p) for p in e["loc"]) or "<root>": e["type"] for e in exc.errors()}
        return "; ".join(f"{name}: {kind}" for name, kind in list(fields.items())[:12])
    return str(exc)


def structured_chain(
    prompt: Any,
    llm: Any,
    schema: type[BaseModel],
    *,
    stage: str,
    normalize: Normalizer | None = None,
    require: Requirement | None = None,
) -> RunnableLambda:
    """A runnable that takes the prompt's inputs and returns a `schema` instance."""

    def parse(message: Any, inputs: dict) -> BaseModel:
        stop = (getattr(message, "response_metadata", None) or {}).get("stopReason")
        if stop == "max_tokens":
            raise ValueError("the reply was cut off at the token limit")
        data = extract_json(_text_of(message))
        if normalize:
            data = normalize(data, inputs)
        result = schema.model_validate(data)
        missing = require(result) if require else []
        if missing:
            raise ValueError("missing required fields: " + ", ".join(missing))
        return result

    def run(inputs: dict, config: RunnableConfig) -> BaseModel:
        prompt_value = prompt.invoke(inputs, config)
        message = llm.invoke(prompt_value, config)
        try:
            return parse(message, inputs)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:  # ValidationError is a ValueError
            first_reason = _describe(exc) if isinstance(exc, ValueError) else type(exc).__name__
        logger.warning("%s: unusable model reply, asking once more (%s)", stage, first_reason)
        retry_messages = prompt_value.to_messages() + [
            AIMessage(content=_text_of(message).strip() or "(empty reply)"),
            HumanMessage(
                content=f"That reply could not be used: {first_reason}. Reply again with only one complete JSON "
                "object in the required format. Use only the clinical data given above; use null when unknown. "
                "Keep it concise."
            ),
        ]
        try:
            return parse(llm.invoke(retry_messages, config), inputs)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            reason = _describe(exc) if isinstance(exc, ValueError) else type(exc).__name__
            raise LLMOutputError(stage, reason) from None

    return RunnableLambda(run, name=f"structured_{stage}")
