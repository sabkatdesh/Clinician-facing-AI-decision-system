"""S8 (M01): every backend module imports with no service env and no network."""

import os
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent

# The modules that did work at import time before M01, plus the retrieval and config modules.
APP_MODULES = (
    "app.api.server",
    "app.config",
    "app.db.supabase_db",
    "app.ingestion.parsers.docling_parser",
    "app.ingestion.run",
    "app.knowledge.embeddings",
    "app.knowledge.store",
    "app.llm.clients",
    "app.llm.prompts",
    "app.pipeline.graph",
    "app.retrieval.v2.llm",
    "app.retrieval.v2.service",
    "app.worker.celery_app",
)
_IMPORT_PROBE = """
import importlib, socket, sys
def blocked(*args, **kwargs):
    raise RuntimeError("network access at import time")
socket.socket.connect = socket.socket.connect_ex = socket.getaddrinfo = blocked
import dotenv, dotenv.main
dotenv.load_dotenv = dotenv.main.load_dotenv = lambda *args, **kwargs: False
for name in sys.argv[1:]:
    importlib.import_module(name)
"""


def test_app_modules_import_without_env_or_network():
    env = dict(os.environ)  # conftest has already removed every service variable
    result = subprocess.run(
        [sys.executable, "-c", _IMPORT_PROBE, *APP_MODULES],
        cwd=TESTS_DIR.parent,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr[-2000:]


def test_chapters_removed():
    assert not (TESTS_DIR.parent / "app" / "retrieval" / "chapters.py").exists()


def test_old_retrieval_removed():
    root = TESTS_DIR.parent / "app"
    old = ("retrieval/search.py", "retrieval/query_builder.py", "retrieval/v2/adapter.py", "pipeline/crag.py")
    assert not [name for name in old if (root / name).exists()]


def test_exam_text_round_trip_removed():
    """M07a: the browser sends findings; it does not write exam text and parse it back (P7, P8)."""
    lib = TESTS_DIR.parent / "frontend" / "src" / "lib"
    assert not (lib / "composeExamText.ts").exists()
    assert not (lib / "examFindings.ts").exists()
