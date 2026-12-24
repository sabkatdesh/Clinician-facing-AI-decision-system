"""A cooperative time limit for one pipeline task (S4).

Celery's own time limits do nothing under `-P solo`, which Windows requires, so the worker sets a deadline and the
pipeline checks it before each node and each model call. A call already in flight is bounded by its own timeout.
"""

import contextlib
import contextvars
import time

from app.errors import PipelineTimeout

PIPELINE_DEADLINE_SECONDS = 900

_deadline: contextvars.ContextVar[float | None] = contextvars.ContextVar("pipeline_deadline", default=None)


@contextlib.contextmanager
def task_deadline(seconds: float = PIPELINE_DEADLINE_SECONDS):
    token = _deadline.set(time.monotonic() + seconds)
    try:
        yield
    finally:
        _deadline.reset(token)


def check() -> None:
    limit = _deadline.get()
    if limit is not None and time.monotonic() > limit:
        raise PipelineTimeout("the pipeline task ran out of time")
