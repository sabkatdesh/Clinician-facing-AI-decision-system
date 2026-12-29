"""Build the retrieval v2 card index and disease-section map on the dev project.

`.venv\\Scripts\\python.exe scripts\\build_retrieval_index.py`. Loading the main project is a separate,
owner-approved step.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.config  # noqa: E402, F401  (loads .env)
from app.knowledge.embeddings import card_embedder  # noqa: E402
from app.knowledge.store import KnowledgeStore  # noqa: E402
from app.pipeline.checkpoint import build_pool  # noqa: E402
from app.retrieval.v2.build import build  # noqa: E402
from eval.retrieval.systems import dev_db_url  # noqa: E402

if __name__ == "__main__":
    print(build(KnowledgeStore(build_pool(dev_db_url(os.environ))), card_embedder(patient=True)))
