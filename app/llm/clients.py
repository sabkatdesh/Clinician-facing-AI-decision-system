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
    return ChatBedrockConverse(
        client=client,
        model=settings["model_id"],
        region_name=settings["region"],
        max_tokens=settings["max_tokens"],
    )


@functools.lru_cache(maxsize=1)
def get_llm() -> Any:
    return _build_llm(llm_settings())


def _record_usage(message: Any) -> None:
    usage = getattr(message, "usage_metadata", None) or {}
    row = {"input_tokens": usage.get("input_tokens", 0), "output_tokens": usage.get("output_tokens", 0)}
    logger.info("llm usage input=%s output=%s", row["input_tokens"], row["output_tokens"])
    settings = llm_settings()
    if not settings["usage_log"]:
        return
    try:
        with open(settings["usage_log"], "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": time.time(), "model": settings["model_id"], **row}) + "\n")
    except OSError as exc:
        logger.warning("could not write the usage log (%s)", type(exc).__name__)


def _call(value: Any, config: RunnableConfig) -> Any:
    deadline.check()
    message = get_llm().invoke(value, config)
    _record_usage(message)
    return message


_alias = RunnableLambda(_call, name="llm")

# Historical names, all the same model (kept so the chains stay as they were).
GPT_OSS_120B = _alias
GPT_OSS_20B = _alias
LLAMA_3_70B = _alias
LLAMA_4_SCOUT = _alias
