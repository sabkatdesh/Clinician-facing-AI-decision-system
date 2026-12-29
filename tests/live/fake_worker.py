"""A real Celery worker with the paid and dead services replaced: the model and card retrieval (M01 #12, #20).

With REAL_MODEL set, only the cards are replaced (M01 #21).

Run by the live tests as a subprocess. Nothing test-specific lives in app/. Synthetic answers only.
FAKE_DIFFERENTIAL_SLEEP makes the differential step slow (so it can be killed); FAKE_VISIBILITY_TIMEOUT shortens redelivery.
"""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
CARD = {
    "disease": "Synthetic fever",
    "label": "AI-checked, not doctor-reviewed",
    "fields": {"clinical_features": {"claims": [{"id": "c1", "text": "synthetic feature"}]}},
    "doses": {"items": []},
    "citations": [{"claim_id": "c1", "source": "Synthetic Guide", "page": 1}],
}


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def reply_for(prompt: str) -> str:
    if '"ranked"' in prompt:
        if os.getenv("FAKE_DIFFERENTIAL_SLEEP"):
            time.sleep(float(os.environ["FAKE_DIFFERENTIAL_SLEEP"]))
        link = {"finding_id": "f1", "claim_id": "c1", "relation": "supports"}
        return json.dumps({"ranked": [{"slug": "synthetic-fever", "links": [link]}], "none_fits": False})
    if "primary_recommendation" in prompt:
        return _fixture("ai_integration_valid.json")
    return json.dumps({"name": "Synthetic Child", "age_months": 48, "sex": "M", "complaints": ["fever", "cough"]})


class FakeModel:
    def invoke(self, value, config=None):
        from langchain_core.messages import AIMessage

        text = value.to_string() if hasattr(value, "to_string") else str(value)
        return AIMessage(content=reply_for(text))


def install() -> None:
    import app.llm.clients as clients
    import app.pipeline.graph as graph

    if not os.getenv("REAL_MODEL"):  # the live soak pays for the real model and fakes the cards only
        model = FakeModel()
        clients.get_llm = lambda: model
        clients.get_llm_for = lambda *args: model
    listed = [{"slug": "synthetic-fever", "name": "Synthetic fever"}]
    retrieval = {"status": "ok", "abstentions": 0, "candidates": listed, "closest": [], "coverage": ["Synthetic fever"]}
    graph.get_retriever = lambda: None
    graph.candidates.find = lambda findings, retriever: (retrieval, {"synthetic-fever": CARD})


def use_process_env_only() -> None:
    """app/config.py loads .env with override=True, which would undo the local Redis URL. The parent passes it all."""
    import dotenv

    dotenv.load_dotenv = lambda *args, **kwargs: False


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    use_process_env_only()
    if sys.argv[1:2] == ["api"]:
        import uvicorn

        uvicorn.run("app.api.server:app", host="127.0.0.1", port=int(sys.argv[2]))
        raise SystemExit
    install()
    from app.worker.celery_app import celery_app

    if os.getenv("FAKE_VISIBILITY_TIMEOUT"):
        celery_app.conf.broker_transport_options = {"visibility_timeout": int(os.environ["FAKE_VISIBILITY_TIMEOUT"])}
    celery_app.worker_main(["worker", "-P", "solo", "-l", "warning", "--without-gossip", "--without-mingle"])
