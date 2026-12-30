import os

import certifi
from dotenv import load_dotenv

load_dotenv(override=True)

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

COHERE_API_KEY = os.environ.get("COHERE_API_KEY")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")
SUPABASE_DB_URL = os.environ.get("SUPABASE_DB_URL")
UPSTASH_REDIS_URL = os.environ.get("UPSTASH_REDIS_URL")


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def langfuse_settings() -> dict:
    """Tracing settings, read at call time so tests can change the environment.

    `capture_content` only has an effect when `app_env` is a dev environment (see app.observability.tracing).
    """
    return {
        "public_key": os.environ.get("LANGFUSE_PUBLIC_KEY") or None,
        "secret_key": os.environ.get("LANGFUSE_SECRET_KEY") or None,
        "host": os.environ.get("LANGFUSE_HOST") or os.environ.get("LANGFUSE_BASE_URL") or None,
        "tracing_enabled": _flag("LANGFUSE_TRACING_ENABLED", True),
        "capture_content": _flag("LANGFUSE_CAPTURE_CONTENT", False),
        "app_env": (os.environ.get("APP_ENV") or "production").strip().lower(),
    }


def llm_settings() -> dict:
    """Bedrock settings (ADR 0013), read at call time. Credentials come from the AWS profile, never from here."""
    return {
        "profile": os.environ.get("AWS_PROFILE") or None,
        "region": os.environ.get("AWS_REGION") or "us-east-1",
        "model_id": os.environ.get("BEDROCK_MODEL_ID") or "us.anthropic.claude-sonnet-4-6",
        "connect_timeout": 10,
        "read_timeout": 180,
        "max_attempts": 2,
        "max_tokens": 16000,
        "usage_log": os.environ.get("LLM_USAGE_LOG") or None,
    }


def embedding_settings() -> dict:
    """Embedding settings (ADR 0014), read at call time. The dimension must match knowledge.chunks.embedding."""
    return {
        "profile": os.environ.get("AWS_PROFILE") or None,
        "region": os.environ.get("AWS_REGION") or "us-east-1",
        "model_id": os.environ.get("EMBEDDING_MODEL_ID") or "amazon.titan-embed-text-v2:0",
        "dimension": int(os.environ.get("EMBEDDING_DIMENSION") or 1024),
        "connect_timeout": 10,
        "read_timeout": 30,
        "max_attempts": 2,
        "usage_log": os.environ.get("LLM_USAGE_LOG") or None,
    }


def card_embedding_settings() -> dict:
    """The model of the retrieval v2 card index (ADR 0018); section chunks keep EMBEDDING_MODEL_ID."""
    settings = embedding_settings()
    return settings | {"model_id": os.environ.get("CARD_EMBEDDING_MODEL_ID") or settings["model_id"]}


def knowledge_db_url() -> str | None:
    """Where the knowledge schema lives; the main database unless KNOWLEDGE_DB_URL says otherwise."""
    return os.environ.get("KNOWLEDGE_DB_URL") or os.environ.get("SUPABASE_DB_URL")


def lab_photo_enabled() -> bool:
    """Reading lab values from a photo (M07b). Off unless switched on; dev only while P10 is open."""
    return _flag("LAB_PHOTO_ENABLED", False)


def lab_photo_model_id() -> str:
    return os.environ.get("LAB_PHOTO_MODEL_ID") or "us.anthropic.claude-haiku-4-5-20251001-v1:0"


def cards_beta() -> bool:
    """AI-checked cards may be shown, labelled (ADR 0016). Off unless CARDS_BETA is "true"."""
    return (os.environ.get("CARDS_BETA") or "").strip().lower() == "true"


def differential_model_id() -> str:
    """Pinned apart from BEDROCK_MODEL_ID: confidence thresholds only hold for the model they were tuned on (M06)."""
    return os.environ.get("DIFFERENTIAL_MODEL_ID") or "openai.gpt-oss-120b-1:0"


def differential_samples() -> int:
    """How many times the differential is asked. M06b picks 3 or 5 from the eval."""
    return max(1, int(os.environ.get("DIFFERENTIAL_SAMPLES") or 3))


def rerank_model_id() -> str:
    """Pinned apart from BEDROCK_MODEL_ID, so changing the pipeline's model does not change retrieval."""
    return os.environ.get("RERANK_MODEL_ID") or "openai.gpt-oss-120b-1:0"


DEFAULT_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"


def allowed_origins() -> list[str]:
    """Browser origins that may call the API (E3)."""
    raw = os.getenv("ALLOWED_ORIGINS") or DEFAULT_ALLOWED_ORIGINS
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
