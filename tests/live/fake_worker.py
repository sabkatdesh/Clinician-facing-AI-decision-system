"""A real Celery worker with the paid and dead services replaced: the model and textbook retrieval (M01 #12, #20).

With REAL_MODEL set, only retrieval is replaced (M01 #21).

Run by the live tests as a subprocess. Nothing test-specific lives in app/. Synthetic answers only.
FAKE_CRAG_SLEEP makes the CRAG step slow (so it can be killed); FAKE_VISIBILITY_TIMEOUT shortens redelivery.
"""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
EXTRA_ANSWER = "SYNTHETIC-EXTRA-ANSWER"
NEEDS_DATA = "SYNTHETIC-NEEDS-DATA"
CRAG_STEPS = (
    "step_1_summarize_rag",
    "step_2_match_primary",
    "step_3_match_alternatives",
    "step_4_gap_analysis",
    "step_5_weigh_evidence",
    "step_6_final_decision",
)


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _crag(prompt: str) -> str:
    ask = NEEDS_DATA in prompt and EXTRA_ANSWER not in prompt
    step = {"step_number": 1, "step_name": "s", "reasoning": "synthetic", "conclusion": "synthetic", "confidence": 0.9}
    reply = {name: step for name in CRAG_STEPS} | {
        "verdict": "uncertain" if ask else "confirmed",
        "confidence_score": 0.5 if ask else 0.95,
        "retry_recommended": ask,
        "validated_primary_diagnosis": "synthetic",
        "final_diagnosis": "synthetic",
        "final_diagnosis_confidence": 0.5 if ask else 0.95,
        "clinical_reasoning_summary": "synthetic",
        "requires_hitl": True,
    }
    if ask:
        reply["missing_data"] = [
            {"category": "history", "description": "s", "why_needed": "s", "question_for_doctor": "synthetic?"}
        ]
    return json.dumps(reply)


def _chapters() -> str:
    match = {"disease_name": "synthetic", "matched_chapters": [{"chapter_number": 1, "chapter_title": "synthetic"}]}
    return json.dumps(dict.fromkeys(("primary_disease", "alternative_disease_1", "alternative_disease_2"), match))


def reply_for(prompt: str) -> str:
    if "step_1_summarize_rag" in prompt:
        if os.getenv("FAKE_CRAG_SLEEP"):
            time.sleep(float(os.environ["FAKE_CRAG_SLEEP"]))
        return _crag(prompt)
    if "matched_chapters" in prompt:
        return _chapters()
    if "step_6_generate_provisional_diagnosis" in prompt:
        return _fixture("exam_cot_valid.json")
    if "rs_examination" in prompt:
        return json.dumps({"overall_findings_summary": "synthetic findings"})
    if "primary_recommendation" in prompt:
        return _fixture("ai_integration_valid.json")
    return json.dumps(
        {
            "general_info": {"name": "Synthetic Child", "age": 4, "gender": "Male"},
            "chief_complaints": {"chief_complaints": ["fever", "cough"]},
            **dict.fromkeys(
                ("general_examination", "vital_signs", "past_medical_history", "drug_history", "socioeconomic_history"),
                {},
            ),
        }
    )


class FakeModel:
    def invoke(self, value, config=None):
        from langchain_core.messages import AIMessage

        text = value.to_string() if hasattr(value, "to_string") else str(value)
        return AIMessage(content=reply_for(text))


def install() -> None:
    import app.llm.clients as clients
    import app.pipeline.graph as graph

    if not os.getenv("REAL_MODEL"):  # the live soak pays for the real model and fakes retrieval only
        model = FakeModel()
        clients.get_llm = lambda: model
    graph.rag_search = lambda **kwargs: [{"content": "synthetic passage", "chapter_title": "synthetic"}]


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
