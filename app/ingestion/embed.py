"""Chunk texts -> vectors, each one saved as soon as it arrives, so a crash or a second database costs nothing."""

from __future__ import annotations

import hashlib
import random
import sqlite3
import time
from array import array
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from pathlib import Path

from botocore.exceptions import ClientError

from app.ingestion.budget import CostMeter
from app.ingestion.chunker import token_count
from app.knowledge.embeddings import Embedder

THROTTLED = {"ThrottlingException", "TooManyRequestsException", "ServiceUnavailableException"}
TRIES = 20  # one unlucky request can lose to the other workers for minutes


def _key(model: str, text: str) -> str:
    return hashlib.sha256(f"{model}\x1f{text}".encode()).hexdigest()


def embed_all(
    texts: Sequence[str],
    embedder: Embedder,
    cache: Path,
    meter: CostMeter,
    workers: int = 4,
    count: Callable[[str], int] = token_count,
    progress: Callable[[str], None] = lambda _: None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[list[float]]:
    keys = [_key(embedder.model_id, text) for text in texts]

    def one(text: str) -> list[float]:
        tokens = int(count(text) * 1.2) + 1  # the embedder does not report tokens; this is on the safe side
        for attempt in range(TRIES):
            ticket = meter.reserve(embedder.model_id, tokens, 0)
            try:
                vector = embedder.embed_query(text)
            except ClientError as exc:
                meter.cancel(ticket)  # refused calls are not billed
                if exc.response["Error"]["Code"] not in THROTTLED or attempt == TRIES - 1:
                    raise
                sleep(min(30, 2**attempt) * random.uniform(1, 1.5))
                continue
            meter.record(ticket, tokens, 0)
            return vector
        raise AssertionError("unreachable")

    cache.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(cache)) as db:
        db.execute("create table if not exists vectors (key text primary key, vector blob not null)")
        known = {row[0] for row in db.execute("select key from vectors")}
        todo = {key: text for key, text in zip(keys, texts, strict=True) if key not in known}
        with ThreadPoolExecutor(max(1, workers)) as pool:
            jobs = {pool.submit(one, text): key for key, text in todo.items()}
            try:
                for done, job in enumerate(as_completed(jobs), start=1):
                    db.execute("insert into vectors values (?, ?)", (jobs[job], array("f", job.result()).tobytes()))
                    db.commit()
                    if done % 250 == 0 or done == len(jobs):
                        progress(f"{done}/{len(jobs)} vectors")
            except BaseException:
                pool.shutdown(cancel_futures=True)
                raise
        stored = dict(db.execute("select key, vector from vectors"))
    return [array("f", stored[key]).tolist() for key in keys]
