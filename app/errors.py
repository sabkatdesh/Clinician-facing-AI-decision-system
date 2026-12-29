"""Typed pipeline errors. `code` is stored and shown to doctors; messages never contain clinical text."""

from __future__ import annotations


class PipelineError(Exception):
    code = "pipeline_error"


class ConfigError(PipelineError):
    code = "config_error"


class LLMOutputError(PipelineError):
    """The model's reply could not be used, even after one repair attempt.

    `reason` names fields and error types only. It must never contain the reply text.
    """

    code = "llm_output_invalid"

    def __init__(self, stage: str, reason: str):
        super().__init__(f"{stage}: {reason}")
        self.stage = stage
        self.reason = reason


class EmbeddingError(PipelineError):
    """An embedding could not be made or used. The message never contains the input text."""

    code = "embedding_failed"


class PipelineTimeout(PipelineError):
    code = "pipeline_timeout"


class NoFindings(PipelineError):
    """Nothing in the intake or the examination that a diagnosis could rest on."""

    code = "no_findings"


class LegacySession(PipelineError):
    """A case started on the graph before M06: it can be read, not resumed."""

    code = "legacy_session"


_AWS_TRANSIENT_CODES = {"ThrottlingException", "ServiceUnavailableException", "InternalServerException"}

_USER_MESSAGES = {
    "config_error": "The system is not configured correctly. Please tell the administrator.",
    "llm_output_invalid": "The AI reply could not be read. Please retry.",
    "embedding_failed": "The knowledge search could not be run. Please retry.",
    "llm_timeout": "The AI model did not answer in time. Please retry.",
    "pipeline_timeout": "This step took too long and was stopped. Please retry.",
    "service_unavailable": "A service the system depends on is unavailable. Please retry in a few minutes.",
    "no_findings": "No findings could be read from this case. Please start a new case with more detail.",
    "legacy_session": "This case was started on an older version. Please start a new case.",
    "internal_error": "Something went wrong while processing this case. Please retry.",
}


def _chain(exc: BaseException):
    """The exception and what it was raised from (explicit causes only)."""
    seen: set[int] = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        yield exc
        exc = exc.__cause__


def _is_llm_timeout(exc: BaseException) -> bool:
    from botocore.exceptions import ConnectTimeoutError, ReadTimeoutError

    return isinstance(exc, (ReadTimeoutError, ConnectTimeoutError))


def is_transient(exc: BaseException) -> bool:
    """Whether a Celery retry can help (S2). Anything not listed here is not retried, so bugs are not hidden.

    Model timeouts are not retried: botocore already tried twice and each try is paid for.
    """
    import httpx
    import psycopg
    import redis
    from botocore.exceptions import ClientError, ConnectionClosedError, EndpointConnectionError
    from kombu.exceptions import OperationalError as BrokerError

    network = (
        psycopg.OperationalError,
        httpx.TransportError,
        redis.exceptions.ConnectionError,
        redis.exceptions.TimeoutError,
        ConnectionError,
        BrokerError,
        ConnectionClosedError,
        EndpointConnectionError,
    )
    for error in _chain(exc):
        if isinstance(error, PipelineError) or _is_llm_timeout(error):
            return False
        if isinstance(error, ClientError):
            return error.response.get("Error", {}).get("Code") in _AWS_TRANSIENT_CODES
        if isinstance(error, network):
            return True
    return False


def error_code(exc: BaseException) -> str:
    """The short code stored on a failed session. Never exception text, which can hold patient data."""
    for error in _chain(exc):
        if isinstance(error, PipelineError):
            return error.code
        if _is_llm_timeout(error):
            return "llm_timeout"
        if type(error).__name__ == "SoftTimeLimitExceeded":
            return "pipeline_timeout"
    return "service_unavailable" if is_transient(exc) else "internal_error"


def user_message(code: str) -> str:
    return _USER_MESSAGES.get(code, _USER_MESSAGES["internal_error"])
