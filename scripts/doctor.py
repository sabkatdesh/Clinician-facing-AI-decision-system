"""Service health check: one PASS/FAIL line per external service (M00).

    .venv\\Scripts\\python.exe scripts\\doctor.py
    .venv\\Scripts\\python.exe scripts\\doctor.py --only titan_embeddings --only knowledge_db

Makes tiny real requests (one chat token, one embedding, one rerank of two words, one row count). Reads credentials from
.env only inside main(). Prints variable *names* and hostnames, never values or URLs with credentials.
Exit code 0 = everything passed, 1 = at least one FAIL.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from urllib.parse import urlparse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:  # allow `python scripts/doctor.py` from anywhere
    sys.path.insert(0, REPO_ROOT)

from app.observability.redact import known_secret_values, scrub_text  # noqa: E402

TIMEOUT_SECONDS = 20
DEFAULT_BEDROCK_MODEL_ID = "us.anthropic.claude-sonnet-4-6"
DEFAULT_EMBEDDING_MODEL_ID = "amazon.titan-embed-text-v2:0"
COHERE_RERANK_URL = "https://api.cohere.com/v1/rerank"


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str  # "PASS" or "FAIL"
    detail: str


@dataclass
class Context:
    env: Mapping[str, str]
    http: object  # needs .get(url, **kw) and .post(url, **kw) returning .status_code and .text
    pg_connect: Callable[[str], object]
    redis_from_url: Callable[[str], object]
    bedrock_converse: Callable[[str, str | None, str], object]  # (region, profile, model id)
    bedrock_embed: Callable[[str, str | None, str], int] | None = None  # returns the vector length


class _Missing(Exception):
    def __init__(self, names: Sequence[str]):
        super().__init__("missing: " + ", ".join(names))


def _require(env: Mapping[str, str], *names: str) -> list[str]:
    missing = [n for n in names if not (env.get(n) or "").strip()]
    if missing:
        raise _Missing(missing)
    return [env[n].strip() for n in names]


def _host(url: str) -> str:
    return urlparse(url).hostname or "unknown-host"


def _url_userinfo(env: Mapping[str, str]) -> list[str]:
    """User names and passwords inside URL-shaped env values (e.g. `postgres.<project ref>` in a DB URL)."""
    found = []
    for value in env.values():
        if value and "://" in value:
            try:
                parts = urlparse(value.strip())
                found += [parts.username or "", parts.password or ""]
            except ValueError:
                continue
    return [v for v in found if len(v) >= 8]


def _clean(text: str, ctx: Context, limit: int = 140) -> str:
    secrets = list(known_secret_values()) + [v.strip() for v in ctx.env.values() if v and len(v.strip()) >= 8]
    secrets += _url_userinfo(ctx.env)
    return scrub_text(" ".join(text.split()), sorted(set(secrets), key=len, reverse=True))[:limit]


def _expect_ok(response, url: str, ctx: Context) -> str:
    if response.status_code == 200:
        return f"HTTP 200 from {_host(url)}"
    raise RuntimeError(f"HTTP {response.status_code} from {_host(url)}: {_clean(getattr(response, 'text', ''), ctx)}")


# ── checks ────────────────────────────────────────────────────────


def check_supabase_rest(ctx: Context) -> str:
    base, key = _require(ctx.env, "SUPABASE_URL", "SUPABASE_SERVICE_KEY")
    url = base.rstrip("/") + "/rest/v1/"
    response = ctx.http.get(url, headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=TIMEOUT_SECONDS)
    return _expect_ok(response, url, ctx)


def check_supabase_postgres(ctx: Context) -> str:
    (db_url,) = _require(ctx.env, "SUPABASE_DB_URL")
    with ctx.pg_connect(db_url) as conn:
        row = conn.execute("select 1").fetchone()
    if row != (1,):
        raise RuntimeError("unexpected result from select 1")
    return f"select 1 ok on {_host(db_url)}"


def check_upstash_redis(ctx: Context) -> str:
    (redis_url,) = _require(ctx.env, "UPSTASH_REDIS_URL")
    if not ctx.redis_from_url(redis_url).ping():
        raise RuntimeError("PING returned a falsy answer")
    return f"PING ok on {_host(redis_url)}"


def check_bedrock_llm(ctx: Context) -> str:
    (region,) = _require(ctx.env, "AWS_REGION")
    profile = (ctx.env.get("AWS_PROFILE") or "").strip() or None
    model = (ctx.env.get("BEDROCK_MODEL_ID") or "").strip() or DEFAULT_BEDROCK_MODEL_ID
    ctx.bedrock_converse(region, profile, model)
    return f"converse ok: {model} in {region}"


def check_titan_embeddings(ctx: Context) -> str:
    (region,) = _require(ctx.env, "AWS_REGION")
    profile = (ctx.env.get("AWS_PROFILE") or "").strip() or None
    model = (ctx.env.get("EMBEDDING_MODEL_ID") or "").strip() or DEFAULT_EMBEDDING_MODEL_ID
    dimension = ctx.bedrock_embed(region, profile, model)
    if dimension != 1024:
        raise RuntimeError(f"{model} returned {dimension} dimensions, the chunks column needs 1024")
    return f"embed ok: {model}, {dimension} dimensions"


def check_knowledge_db(ctx: Context) -> str:
    name = "KNOWLEDGE_DB_URL" if (ctx.env.get("KNOWLEDGE_DB_URL") or "").strip() else "SUPABASE_DB_URL"
    (db_url,) = _require(ctx.env, name)
    with ctx.pg_connect(db_url) as conn:
        (chunks,) = conn.execute("select count(*) from knowledge.chunks").fetchone()
    return f"knowledge schema ok on {_host(db_url)}, {chunks} chunks"


def check_cohere(ctx: Context) -> str:
    (key,) = _require(ctx.env, "COHERE_API_KEY")
    body = {"model": "rerank-english-v3.0", "query": "ping", "documents": ["ping", "pong"], "top_n": 1}
    response = ctx.http.post(
        COHERE_RERANK_URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=TIMEOUT_SECONDS
    )
    return _expect_ok(response, COHERE_RERANK_URL, ctx)


CHECKS: dict[str, Callable[[Context], str]] = {
    "supabase_rest": check_supabase_rest,
    "supabase_postgres": check_supabase_postgres,
    "upstash_redis": check_upstash_redis,
    "bedrock_llm": check_bedrock_llm,
    "titan_embeddings": check_titan_embeddings,
    "knowledge_db": check_knowledge_db,
    "cohere": check_cohere,
}


# ── runner ────────────────────────────────────────────────────────


def _selected(name: str, only: Sequence[str] | None) -> bool:
    return not only or any(name == o or name.split("[")[0] == o for o in only)


def run_checks(ctx: Context, only: Sequence[str] | None = None) -> list[CheckResult]:
    results = []
    for name, check in CHECKS.items():
        if not _selected(name, only):
            continue
        try:
            results.append(CheckResult(name, "PASS", check(ctx)))
        except _Missing as exc:
            results.append(CheckResult(name, "FAIL", str(exc)))
        except Exception as exc:  # noqa: BLE001 - a doctor must report every failure, never crash
            results.append(CheckResult(name, "FAIL", f"{type(exc).__name__}: {_clean(str(exc), ctx)}"))
    return results


def build_default_context(env: Mapping[str, str]) -> Context:
    import httpx
    import psycopg
    import redis

    def bedrock_converse(region: str, profile: str | None, model_id: str):
        import boto3
        from botocore.config import Config

        config = Config(connect_timeout=10, read_timeout=TIMEOUT_SECONDS, retries={"total_max_attempts": 1})
        client = boto3.Session(profile_name=profile, region_name=region).client("bedrock-runtime", config=config)
        return client.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": "ping"}]}],
            inferenceConfig={"maxTokens": 16},
        )

    def bedrock_embed(region: str, profile: str | None, model_id: str) -> int:
        import json

        import boto3
        from botocore.config import Config

        config = Config(connect_timeout=10, read_timeout=TIMEOUT_SECONDS, retries={"total_max_attempts": 1})
        client = boto3.Session(profile_name=profile, region_name=region).client("bedrock-runtime", config=config)
        response = client.invoke_model(modelId=model_id, body=json.dumps({"inputText": "ping"}))
        return len(json.loads(response["body"].read())["embedding"])

    return Context(
        env=env,
        http=httpx.Client(follow_redirects=False),
        pg_connect=lambda url: psycopg.connect(url, connect_timeout=TIMEOUT_SECONDS),
        redis_from_url=lambda url: redis.Redis.from_url(url, socket_connect_timeout=TIMEOUT_SECONDS),
        bedrock_converse=bedrock_converse,
        bedrock_embed=bedrock_embed,
    )


def main(argv: Sequence[str] | None = None, ctx: Context | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check every external service the pipeline depends on.")
    parser.add_argument("--only", action="append", help="check name (e.g. knowledge_db); repeatable")
    args = parser.parse_args(argv)

    if ctx is None:
        from dotenv import load_dotenv

        load_dotenv()
        ctx = build_default_context(os.environ)

    results = run_checks(ctx, args.only)
    width = max((len(r.name) for r in results), default=10)
    for r in results:
        print(f"{r.status:<4}  {r.name:<{width}}  {r.detail}")
    passed = sum(r.status == "PASS" for r in results)
    print(f"\n{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
