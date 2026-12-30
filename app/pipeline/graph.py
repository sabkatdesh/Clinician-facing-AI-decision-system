"""
graph.py — the LangGraph pipeline, checkpointed in Supabase Postgres (M06).

    1A -> 1B -> HITL 1 -> HITL 2 -> findings -> candidate cards -> differential -> verify -> confidence
      -> HITL 3 -> report
    confidence -> HITL 3b (targeted questions, at most 2 rounds) -> findings, when it is not high

The model writes the exam advice (1B) and, at the differential, only ids that point at card claims. Retrieval,
citation checks and the report are code (app/pipeline/diagnosis/). Every node logs to Supabase.
"""

import logging
import functools
import time
from typing import Optional, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

import app.db.supabase_db as db
from app import deadline
from app.config import differential_samples
from app.errors import LegacySession
from app.llm.prompts import structured_chief_complaints, systemic_examination_recommendation
from app.observability.tracing import run_config
from app.pipeline.checkpoint import get_checkpointer
from app.pipeline.diagnosis import candidates, confidence, differential, missing, report, verifier
from app.pipeline.diagnosis.findings import age_in_months, build_findings
from app.pipeline.diagnosis.intake import IntakeForm, to_summary
from app.pipeline.diagnosis.intake import child as lab_child
from app.pipeline.diagnosis.labs import merge as merge_labs
from app.pipeline.diagnosis.labs import rows as lab_rows
from app.retrieval.v2.service import get_retriever
from app.validation.validators import validate_ai_integration_output, handle_incomplete_output

FLOW_VERSION = 2  # a thread without it was started on the graph before M06 and is read-only

# ─────────────────────────────────────────────
# STATE
# ─────────────────────────────────────────────

logger = logging.getLogger(__name__)


class PipelineState(TypedDict):
    # ── Input ──
    flow_version:   int
    chief_complain: str
    intake:         Optional[dict]  # the form as data (M07a); None when only the text was sent

    # ── Supabase IDs (injected by run_pipeline, carried through state) ──
    session_id:  Optional[str]
    doctor_id:   Optional[str]
    patient_id:  Optional[str]

    # ── Stage 1A / 1B ──
    patient_info: Optional[dict]
    exam_recommendation: Optional[object]

    # ── HITL #1 ──
    doctor_approved_recommendation: Optional[bool]
    doctor_modified_recommendation: Optional[str]

    # ── HITL #2 ──
    systemic_examination_text: Optional[str]
    exam_findings: Optional[list]
    labs: Optional[list]  # results as typed, one per test (M07b); flags are worked out when findings are built

    # ── Diagnosis: plain dicts, so a class change cannot break a checkpoint ──
    findings: Optional[dict]
    retrieval: Optional[dict]
    cards: Optional[dict]
    differential_samples: Optional[list]
    differential: Optional[dict]
    confidence: Optional[dict]

    # ── HITL #3b ──
    missing_items: Optional[list]
    missing_round: Optional[int]
    pending_answers: Optional[dict]
    answer_log: Optional[list]

    # ── HITL #3 ──
    doctor_decision: Optional[dict]


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _traced_config(thread_id: str) -> dict:
    """LangGraph config for `app.stream`: the thread id plus the Langfuse callback when tracing is on (M00)."""
    return run_config(thread_id)


def _ids(state: PipelineState) -> tuple:
    """Extract (session_id, doctor_id, patient_id) from state. Safe defaults for terminal runner."""
    return (
        state.get("session_id")  or "",
        state.get("doctor_id")   or "",
        state.get("patient_id")  or "",
    )


def _begin(state: PipelineState, stage: str) -> float:
    if state.get("session_id"):
        db.update_session_stage(state["session_id"], stage)
    return time.time()


def _log(state: PipelineState, stage: str, stage_input, stage_output, started_at: float) -> None:
    session_id, doctor_id, _ = _ids(state)
    if session_id:
        db.log_stage(
            session_id=session_id,
            doctor_id=doctor_id,
            stage_name=stage,
            stage_input=stage_input,
            stage_output=stage_output,
            started_at=started_at,
        )


# ─────────────────────────────────────────────
# NODES
# ─────────────────────────────────────────────

def stage_1a(state: PipelineState) -> dict:
    session_id, _, patient_id = _ids(state)
    t0 = time.time()

    form = state.get("intake")
    if form:  # the form was sent as data: nothing for a model to read
        patient_info = to_summary(IntakeForm.model_validate(form)).model_dump()
    else:
        patient_info = structured_chief_complaints.invoke({"info": state["chief_complain"]}).model_dump()
        printed_age = age_in_months(state["chief_complain"])
        if printed_age is not None:  # the form's own age wins over the model's reading of it
            patient_info["age_months"] = printed_age

    # Update patient demographics in Supabase
    if patient_id:
        db.update_patient_from_stage_1a(patient_id, patient_info)

    _log(state, "stage_1a", {"chief_complain": state["chief_complain"], "intake": form}, patient_info, t0)
    return {"patient_info": patient_info}


def stage_1b(state: PipelineState) -> dict:
    session_id, doctor_id, _ = _ids(state)
    t0 = time.time()

    recommendation = systemic_examination_recommendation.invoke({
        "structured_info": state["patient_info"]
    })

    is_valid, errors = validate_ai_integration_output(recommendation)
    if not is_valid:
        logger.warning("stage_1b: the exam advice is incomplete (%d problems)", len(errors))
        recommendation = handle_incomplete_output(recommendation, errors)

    if session_id:
        db.log_stage(
            session_id   = session_id,
            doctor_id    = doctor_id,
            stage_name   = "stage_1b",
            stage_input  = state["patient_info"],
            stage_output = recommendation,
            started_at   = t0,
        )

    return {"exam_recommendation": recommendation}


def hitl_approval_node(state: PipelineState) -> dict:
    """HITL #1 — Doctor approves or modifies exam recommendation."""

    if state.get("doctor_approved_recommendation") is not None:
        return {}

    session_id, doctor_id, _ = _ids(state)
    rec     = state["exam_recommendation"]
    primary = rec.primary_recommendation
    alt1    = rec.alternative_1
    alt2    = rec.alternative_2

    display = (
        "\n" + "=" * 70 + "\n"
        "HITL PAUSE #1 — EXAM RECOMMENDATION APPROVAL\n"
        + "=" * 70 + "\n\n"
        f"PRIMARY  (rank 1): {primary.exam_types}  |  Confidence: {primary.confidence_score:.0%}\n"
        f"  Why: {primary.why_recommended}\n\n"
        f"ALT 1    (rank 2): {alt1.exam_types}  |  Confidence: {alt1.confidence_score:.0%}\n"
        f"  Why: {alt1.why_recommended}\n\n"
        f"ALT 2    (rank 3): {alt2.exam_types}  |  Confidence: {alt2.confidence_score:.0%}\n"
        f"  Why: {alt2.why_recommended}\n\n"
        f"Clinical Summary:\n  {rec.clinical_summary}\n\n"
        + "=" * 70 + "\n"
        "Options:\n"
        "  [A] Approve and proceed\n"
        "  [M] Type a modified recommendation\n"
        + "=" * 70 + "\n"
    )
    interrupt_payload = {
        "type":                   "recommendation_approval",
        "recommendation_summary": display,
        "message":                "Doctor: approve [A] or type modified recommendation [M]",
    }

    # Log the HITL pause
    interrupt(interrupt_payload)
    return {}


def hitl_exam_input_node(state: PipelineState) -> dict:
    """HITL #2 — the doctor records the examination."""

    if state.get("systemic_examination_text") or state.get("exam_findings"):
        return {}

    session_id, doctor_id, _ = _ids(state)
    approved   = state.get("doctor_approved_recommendation")
    modified   = state.get("doctor_modified_recommendation", "")
    rec        = state["exam_recommendation"]
    exam_types = (
        rec.primary_recommendation.exam_types
        if approved
        else (modified or rec.primary_recommendation.exam_types)
    )

    display = (
        "\n" + "=" * 70 + "\n"
        "HITL PAUSE #2 — SYSTEMIC EXAMINATION INPUT\n"
        + "=" * 70 + "\n\n"
        f"Recommended examination systems: {exam_types}\n\n"
        "Please type the full systemic examination findings.\n"
        "Include: Inspection, Palpation, Percussion, Auscultation\n"
        "for each recommended system.\n\n"
        + "=" * 70 + "\n"
    )
    interrupt({
        "type":                "exam_input",
        "recommended_systems": exam_types,
        "summary":             display,
        "message":             "Doctor: please enter systemic examination findings",
    })
    return {}


def findings_node(state: PipelineState) -> dict:
    t0 = _begin(state, "findings_node")
    out, log = {}, state.get("answer_log") or []
    pending = state.get("pending_answers")
    if pending:  # a round of answers just came in
        asked = {x["item_id"]: x for x in state.get("missing_items") or []}
        round_number = (state.get("missing_round") or 0) + 1
        log = log + [
            {**a, "claim": asked[a["item_id"]]["claim"], "round": round_number, "note": pending.get("note")}
            for a in pending["answers"]
        ]
        out = {"answer_log": log, "missing_round": round_number, "pending_answers": None}
    labs = state.get("labs") or []
    if pending:
        results = [a["result"] for a in pending["answers"] if a.get("result")]
        labs = merge_labs(labs, (pending.get("labs") or []) + results)
        out["labs"] = labs
    patient = state["patient_info"]
    child = lab_child(state.get("intake"), patient.get("age_months"), patient.get("sex"))
    findings = build_findings(
        patient,
        state.get("exam_findings"),
        state.get("systemic_examination_text") or "",
        state["chief_complain"],
        log,
        lab_rows(labs, child),
    )
    _log(state, "findings_node", {"systemic_examination_text": state.get("systemic_examination_text")}, findings, t0)
    return {**out, "findings": findings}


def candidate_node(state: PipelineState) -> dict:
    t0 = _begin(state, "candidate_node")
    retrieval, cards = candidates.find(state["findings"], get_retriever())
    _log(state, "candidate_node", state["findings"], retrieval, t0)
    return {"retrieval": retrieval, "cards": cards}


def differential_node(state: PipelineState) -> dict:
    t0 = _begin(state, "differential_node")
    samples = differential.sample(state["findings"], state["cards"], state["retrieval"], n=differential_samples())
    _log(state, "differential_node", state["findings"], {"samples": samples}, t0)
    return {"differential_samples": samples}


def verify_node(state: PipelineState) -> dict:
    t0 = _begin(state, "verify_node")
    samples, cards, findings = state["differential_samples"], state["cards"], state["findings"]
    checked = [verifier.verify(reply, cards, findings) for reply in samples]
    result = verifier.merge(checked, samples, findings, cards, state["retrieval"])
    _log(state, "verify_node", {"samples": len(samples)}, result, t0)
    return {"differential": result}


def confidence_node(state: PipelineState) -> dict:
    t0 = _begin(state, "confidence_node")
    result = confidence.assess(state["differential"], state["retrieval"], confidence.load_thresholds())
    items = []
    if result["band"] != "high" and (state.get("missing_round") or 0) < missing.MAX_ROUNDS:
        items = missing.select(state["differential"], state.get("answer_log") or [])
    _log(state, "confidence_node", None, {"confidence": result, "missing_items": items}, t0)
    return {"confidence": result, "missing_items": items}


def _after_confidence(state: PipelineState) -> str:
    return "hitl_missing_data_node" if state.get("missing_items") else "hitl_diagnosis_node"


def hitl_missing_data_node(state: PipelineState) -> dict:
    """HITL #3b — targeted questions. The doctor may answer "not available" to any of them."""
    if state.get("pending_answers"):
        return {}

    interrupt({
        "type": "missing_data",
        "items": state["missing_items"],
        "round": (state.get("missing_round") or 0) + 1,
        "confidence": state["confidence"],
    })
    return {}


def hitl_diagnosis_node(state: PipelineState) -> dict:
    """HITL #3 — the doctor names the diagnosis. This is the last step; the report is written from the answer."""
    decision = state.get("doctor_decision")
    if decision:
        session_id, doctor_id, patient_id = _ids(state)
        if session_id:  # an upsert, so a redelivered task writes the same row
            row = report.to_report(
                state["differential"],
                decision,
                rounds=state.get("missing_round") or 0,
                confidence=state.get("confidence"),
            )
            db.save_final_report(session_id, patient_id, doctor_id, row)
        return {}

    interrupt({
        "type": "diagnosis_approval",
        "differential": state["differential"],
        "confidence": state.get("confidence"),
    })
    return {}


# ─────────────────────────────────────────────
# GRAPH
# ─────────────────────────────────────────────

def _guarded(node):
    """Stop before the next node once the task's deadline has passed (S4)."""

    @functools.wraps(node)
    def run(state: PipelineState) -> dict:
        deadline.check()
        return node(state)

    return run


workflow = StateGraph(PipelineState)

workflow.add_node("stage_1a",             _guarded(stage_1a))
workflow.add_node("stage_1b",             _guarded(stage_1b))
workflow.add_node("hitl_approval_node",   _guarded(hitl_approval_node))
workflow.add_node("hitl_exam_input_node", _guarded(hitl_exam_input_node))
workflow.add_node("findings_node",        _guarded(findings_node))
workflow.add_node("candidate_node",       _guarded(candidate_node))
workflow.add_node("differential_node",    _guarded(differential_node))
workflow.add_node("verify_node",          _guarded(verify_node))
workflow.add_node("confidence_node",      _guarded(confidence_node))
workflow.add_node("hitl_missing_data_node", _guarded(hitl_missing_data_node))
workflow.add_node("hitl_diagnosis_node",  _guarded(hitl_diagnosis_node))

workflow.add_edge(START,                  "stage_1a")
workflow.add_edge("stage_1a",             "stage_1b")
workflow.add_edge("stage_1b",             "hitl_approval_node")
workflow.add_edge("hitl_approval_node",   "hitl_exam_input_node")
workflow.add_edge("hitl_exam_input_node", "findings_node")
workflow.add_edge("findings_node",        "candidate_node")
workflow.add_edge("candidate_node",       "differential_node")
workflow.add_edge("differential_node",    "verify_node")
workflow.add_edge("verify_node",          "confidence_node")
workflow.add_conditional_edges(
    "confidence_node", _after_confidence, ["hitl_missing_data_node", "hitl_diagnosis_node"]
)
workflow.add_edge("hitl_missing_data_node", "findings_node")
workflow.add_edge("hitl_diagnosis_node",  END)


@functools.lru_cache(maxsize=1)
def get_app():
    """The compiled graph. Built on first use, so importing this module opens no connection (S8)."""
    return workflow.compile(checkpointer=get_checkpointer())


# ─────────────────────────────────────────────
# API FUNCTIONS — called by Celery tasks / FastAPI
# ─────────────────────────────────────────────

def is_legacy(values: dict) -> bool:
    return bool(values) and values.get("flow_version") != FLOW_VERSION


def run_pipeline(
    thread_id:      str,
    chief_complain: str,
    session_id:     str = "",
    doctor_id:      str = "",
    patient_id:     str = "",
    intake:         Optional[dict] = None,
) -> dict:
    """Start the pipeline. Runs until the first HITL pause.

    Called again for the same thread (a retry or a redelivered task) it continues from the checkpoint.
    """
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}

    initial_state: PipelineState = dict.fromkeys(PipelineState.__annotations__)
    initial_state.update(
        flow_version=FLOW_VERSION,
        chief_complain=chief_complain,
        intake=intake,
        session_id=session_id,
        doctor_id=doctor_id,
        patient_id=patient_id,
    )

    snapshot = app.get_state(config)
    if snapshot.values:
        if is_legacy(snapshot.values):
            raise LegacySession("started before M06")
        initial_state = None  # continue; finished nodes are not run again

    if initial_state is not None or snapshot.next:
        for event in app.stream(initial_state, _traced_config(thread_id)):
            pass

    return get_pipeline_state(thread_id)


def get_pipeline_state(thread_id: str) -> dict:
    """Returns current LangGraph state + which HITL node it's paused at."""
    app = get_app()
    config     = {"configurable": {"thread_id": thread_id}}
    state      = app.get_state(config)

    if not state:
        return {"status": "not_found"}

    legacy     = is_legacy(state.values)
    next_nodes = list(state.next) if state.next and not legacy else []

    paused_at = None
    if   "hitl_approval_node"   in next_nodes: paused_at = "hitl_1_recommendation_approval"
    elif "hitl_exam_input_node" in next_nodes: paused_at = "hitl_2_exam_input"
    elif "hitl_missing_data_node" in next_nodes: paused_at = "hitl_3b_missing_data"
    elif "hitl_diagnosis_node"  in next_nodes: paused_at = "hitl_3_diagnosis_approval"

    return {
        "values":    state.values,
        "checkpoint_id": state.config.get("configurable", {}).get("checkpoint_id"),
        "interrupt":     next((i.value for t in state.tasks for i in t.interrupts), None),
        "paused_at": paused_at,
        "next":      next_nodes,
        "legacy":    legacy,
        "status":    "complete" if not next_nodes else "paused",
    }


def _apply_answer(app, config: dict, values: dict, expected_checkpoint_id: Optional[str]) -> None:
    """Write the doctor's answer, unless the graph has moved past the pause it was given for (S10)."""
    snapshot = app.get_state(config)
    if is_legacy(snapshot.values):
        raise LegacySession("started before M06")
    current = snapshot.config.get("configurable", {}).get("checkpoint_id")
    if expected_checkpoint_id is None or current == expected_checkpoint_id:
        app.update_state(config, values)


def resume_after_approval(
    thread_id: str, approved: bool, modified_recommendation: str = "", expected_checkpoint_id: Optional[str] = None
) -> dict:
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}
    _apply_answer(app, config, {
        "doctor_approved_recommendation": approved,
        "doctor_modified_recommendation": modified_recommendation if not approved else "",
    }, expected_checkpoint_id)
    for event in app.stream(None, _traced_config(thread_id)): pass
    return get_pipeline_state(thread_id)


def resume_after_exam_input(
    thread_id: str,
    exam_text: str,
    exam_findings: Optional[list] = None,
    expected_checkpoint_id: Optional[str] = None,
    labs: Optional[list] = None,
) -> dict:
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}
    values = {"systemic_examination_text": exam_text, "exam_findings": exam_findings, "labs": labs or []}
    _apply_answer(app, config, values, expected_checkpoint_id)
    for event in app.stream(None, _traced_config(thread_id)): pass
    return get_pipeline_state(thread_id)


def resume_after_missing_data(
    thread_id: str,
    answers: list,
    note: str = "",
    expected_checkpoint_id: Optional[str] = None,
    labs: Optional[list] = None,
) -> dict:
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}
    pending = {"answers": answers, "note": note, "labs": labs or []}
    _apply_answer(app, config, {"pending_answers": pending}, expected_checkpoint_id)
    for event in app.stream(None, _traced_config(thread_id)): pass
    return get_pipeline_state(thread_id)


def resume_after_diagnosis_approval(
    thread_id: str, decision: dict, expected_checkpoint_id: Optional[str] = None
) -> dict:
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}
    _apply_answer(app, config, {"doctor_decision": decision}, expected_checkpoint_id)
    for event in app.stream(None, _traced_config(thread_id)): pass
    return get_pipeline_state(thread_id)


# ─────────────────────────────────────────────
# TERMINAL RUNNER — local testing without FastAPI
# ─────────────────────────────────────────────

def _read_block(prompt: str) -> str:
    print(f"\n{prompt} (type END on a new line to finish):")
    lines = []
    while (line := input()).strip().upper() != "END":
        lines.append(line)
    return "\n".join(lines)


if __name__ == "__main__":
    import json
    import uuid

    thread_id = str(uuid.uuid4())
    print(f"\nThread ID: {thread_id}")
    state = run_pipeline(thread_id, _read_block("Chief complaints"))
    print(state["interrupt"]["recommendation_summary"])

    if input("\nApprove recommendation? [A/M]: ").strip().upper() == "A":
        resume_after_approval(thread_id, approved=True)
    else:
        resume_after_approval(thread_id, approved=False, modified_recommendation=input("Modified:\n> ").strip())

    state = resume_after_exam_input(thread_id, _read_block("Systemic examination findings"))
    while state["paused_at"] == "hitl_3b_missing_data":
        answers = []
        for item in state["values"]["missing_items"]:
            reply = input(f"\n{item['question']} [y/n/skip]: ").strip().lower()
            status = {"y": "present", "n": "absent"}.get(reply, "not_available")
            answers.append({"item_id": item["item_id"], "status": status})
        state = resume_after_missing_data(thread_id, answers)
    print(json.dumps(state["values"]["differential"], indent=2))

    name = input("\nYour diagnosis (empty = undetermined):\n> ").strip()
    decision = {"decision": "other", "diagnosis_text": name} if name else {"decision": "undetermined"}
    resume_after_diagnosis_approval(thread_id, decision)
    print("PIPELINE COMPLETE")
