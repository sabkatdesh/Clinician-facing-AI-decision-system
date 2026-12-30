"""The one LLM client: Claude on Amazon Bedrock (ADR 0013).

Every historical model name is an alias of it, so the chains in the pipeline did not change. Nothing is built at
import time (S8): the client is created on the first call. Only token counts are logged, never content.
"""

import functools
import json
import logging
import time
from typing import Any

from langchain_core.runnables import RunnableConfig, RunnableLambda

from app import deadline
from app.config import llm_settings

logger = logging.getLogger(__name__)


def _build_llm(settings: dict) -> Any:
    import boto3
    from botocore.config import Config
    from langchain_aws import ChatBedrockConverse

    session = boto3.Session(profile_name=settings["profile"], region_name=settings["region"])
    client = session.client(
        "bedrock-runtime",
        config=Config(
            connect_timeout=settings["connect_timeout"],
            read_timeout=settings["read_timeout"],
            retries={"total_max_attempts": settings["max_attempts"], "mode": "standard"},
        ),
    )
    extra = {} if settings.get("temperature") is None else {"temperature": settings["temperature"]}
    return ChatBedrockConverse(
        client=client,
        model=settings["model_id"],
        region_name=settings["region"],
        max_tokens=settings["max_tokens"],
        **extra,
    )


@functools.lru_cache(maxsize=1)
def get_llm() -> Any:
    return _build_llm(llm_settings())


@functools.lru_cache(maxsize=4)
def get_llm_for(model_id: str, temperature: float | None, max_tokens: int) -> Any:
    """A model pinned apart from BEDROCK_MODEL_ID, for a step whose thresholds were tuned on it."""
    return _build_llm(llm_settings() | {"model_id": model_id, "temperature": temperature, "max_tokens": max_tokens})


def llm_for(model_id: str, *, temperature: float | None, max_tokens: int) -> RunnableLambda:
    def call(value: Any, config: RunnableConfig) -> Any:
        deadline.check()
        message = get_llm_for(model_id, temperature, max_tokens).invoke(value, config)
        _record_usage(message, model_id)
        return message

    return RunnableLambda(call, name="llm")


def record_usage(model_id: str, input_tokens: int, output_tokens: int) -> None:
    """Token counts only, to the log and to `LLM_USAGE_LOG` if set."""
    row = {"input_tokens": input_tokens, "output_tokens": output_tokens}
    logger.info("llm usage input=%s output=%s", input_tokens, output_tokens)
    path = llm_settings()["usage_log"]
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": time.time(), "model": model_id, **row}) + "\n")
    except OSError as exc:
        logger.warning("could not write the usage log (%s)", type(exc).__name__)


def _record_usage(message: Any, model_id: str | None = None) -> None:
    usage = getattr(message, "usage_metadata", None) or {}
    record_usage(
        model_id or llm_settings()["model_id"], usage.get("input_tokens", 0), usage.get("output_tokens", 0)
    )


def _call(value: Any, config: RunnableConfig) -> Any:
    deadline.check()
    message = get_llm().invoke(value, config)
    _record_usage(message)
    return message


_alias = RunnableLambda(_call, name="llm")

# Historical names, all the same model (kept so the chains stay as they were).
GPT_OSS_120B = _alias
GPT_OSS_20B = _alias
