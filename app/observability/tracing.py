"""Langfuse tracing for the LangGraph pipeline (M00, ADR 0012).

Design rules:
- Callbacks travel in the `config` given to `app.stream(...)`; no graph node is edited.
- Metadata-only by default: input/output/metadata payloads are replaced by a placeholder. Content is captured
  only when LANGFUSE_CAPTURE_CONTENT=true AND APP_ENV is a dev environment (synthetic cases only). Secrets are
  scrubbed in both modes.
- Error text never leaves the process: only the exception type name is sent (pydantic parse errors contain LLM
  output; interrupt payloads contain clinical text).
- Fail open: any tracing problem is logged and the pipeline runs untraced.

`langfuse` is imported lazily, so importing this module is cheap and safe.
"""

from __future__ import annotations

import atexit
import logging
import threading
from collections.abc import Callable
from typing import Any

from app.config import langfuse_settings
from app.observability.redact import scrub

logger = logging.getLogger(__name__)

_DEV_ENVIRONMENTS = frozenset({"dev", "development", "local"})
_lock = threading.Lock()
_state: dict[str, Any] = {"client": None, "failed": False, "atexit": False}
_handler_class_cache: type | None = None


def capture_content_enabled(settings: dict | None = None) -> bool:
    settings = langfuse_settings() if settings is None else settings
    return bool(settings["capture_content"]) and settings["app_env"] in _DEV_ENVIRONMENTS


def _size(data: Any) -> int:
    try:
        return len(str(data))
    except Exception:  # noqa: BLE001 - size is only a hint
        return -1


def make_mask(capture_content: bool) -> Callable[..., Any]:
    """Build the function Langfuse calls on every input, output and metadata payload."""

    def mask(*, data: Any, **_: Any) -> Any:
        if data is None:
            return None
        if capture_content:
            return scrub(data)
        return {"redacted": True, "type": type(data).__name__, "chars": _size(data)}

    return mask


def _make_client(settings: dict, mask: Callable[..., Any]) -> Any:
    from langfuse import Langfuse

    return Langfuse(
        public_key=settings["public_key"],
        secret_key=settings["secret_key"],
        base_url=settings["host"],
        tracing_enabled=True,
        mask=mask,
    )


def _handler_class() -> type:
    """A CallbackHandler subclass that never sends exception text."""
    global _handler_class_cache
    if _handler_class_cache is None:
        from langfuse.langchain import CallbackHandler

        class SafeCallbackHandler(CallbackHandler):
            def _get_error_level_and_status_message(self, error: BaseException):
                level, _ = super()._get_error_level_and_status_message(error)
                return level, type(error).__name__

        _handler_class_cache = SafeCallbackHandler
    return _handler_class_cache


def _make_handler(settings: dict) -> Any:
    return _handler_class()(public_key=settings["public_key"])


def _ensure_client(settings: dict) -> Any:
    with _lock:
        if _state["client"] is not None:
            return _state["client"]
        if _state["failed"]:
            return None
        try:
            _state["client"] = _make_client(settings, make_mask(capture_content_enabled(settings)))
        except Exception as exc:  # noqa: BLE001 - fail open
            _state["failed"] = True
            logger.warning("Langfuse tracing disabled: client failed to start (%s)", type(exc).__name__)
            return None
        if not _state["atexit"]:
            atexit.register(flush)
            _state["atexit"] = True
        return _state["client"]


def run_config(thread_id: str) -> dict:
    """LangGraph `config` for one stream call: the thread id, plus a tracing callback when tracing is on."""
    base: dict = {"configurable": {"thread_id": thread_id}}
    try:
        settings = langfuse_settings()
        if not settings["tracing_enabled"] or not settings["public_key"] or not settings["secret_key"]:
            return base
        if _ensure_client(settings) is None:
            return base
        handler = _make_handler(settings)
    except Exception as exc:  # noqa: BLE001 - fail open
        logger.warning("Langfuse tracing skipped for this run (%s)", type(exc).__name__)
        return base
    return {
        **base,
        "callbacks": [handler],
        "metadata": {"langfuse_session_id": thread_id, "langfuse_tags": ["pipeline"]},
    }


def flush() -> None:
    client = _state["client"]
    if client is None:
        return
    try:
        client.flush()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Langfuse flush failed (%s)", type(exc).__name__)


def _reset_for_tests() -> None:
    _state.update({"client": None, "failed": False})
