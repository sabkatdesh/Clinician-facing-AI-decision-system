"""Live and paid, M01 #21: synthetic cases on the real model. Only textbook retrieval is faked (its index is gone).

It costs money: about $1 a session. Run it only with the owner's yes.

    AWS_PROFILE, AWS_REGION   the Bedrock credentials, in .env; or SOAK_AWS_PROFILE, SOAK_AWS_REGION in the shell
                              (the offline harness removes AWS_* from the environment)
    SOAK_SESSIONS             how many sessions (default 1)
    SOAK_BUDGET_USD           stop before the next session could pass this (default 12)
"""

import importlib.util
import json
import os
import time
from pathlib import Path

import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("live_stack", ROOT / "tests" / "live" / "stack.py")
live_stack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live_stack)

pytestmark = pytest.mark.live

AWS = {
    name: value
    for name in ("AWS_PROFILE", "AWS_REGION", "BEDROCK_MODEL_ID")
    if (value := os.environ.get(f"SOAK_{name}") or dotenv_values(ROOT / ".env").get(name))
}
SESSIONS = int(os.environ.get("SOAK_SESSIONS", "1"))
BUDGET_USD = float(os.environ.get("SOAK_BUDGET_USD", "12"))
USD_PER_MTOK = (3.30, 16.50)  # input, output; assumed `us.` profile price (ADR 0013)

ANSWERS = {
    "hitl_1_recommendation_approval": {"approved": True},
    "hitl_2_exam_input": {
        "exam_text": "Synthetic. RS: tachypnoea 52/min, subcostal indrawing, crackles right base. CVS: normal. "
        "GIT: soft abdomen. SpO2 93% on room air. Temperature 39.1 C."
    },
    "hitl_3_diagnosis_approval": {"approved": True},
    "hitl_3b_crag_missing_data": {
        "additional_data": "Synthetic. CBC: WBC 17,000, neutrophils 78%. CRP 64. Chest film: right lower zone "
        "consolidation. No TB contact. Immunised to date. No previous wheeze."
    },
    "hitl_4_crag_confirmation": {"confirmed": True, "doctor_final_note": ""},
}


def _spent(usage_log: Path) -> float:
    if not usage_log.exists():
        return 0.0
    rows = [json.loads(line) for line in usage_log.read_text(encoding="utf-8").splitlines() if line]
    return sum(r["input_tokens"] * USD_PER_MTOK[0] + r["output_tokens"] * USD_PER_MTOK[1] for r in rows) / 1e6


def _run_case(stack, complaint: str) -> tuple[str, int]:
    thread_id = stack.start(complaint)
    answered = 0
    deadline = time.time() + 1500
    while time.time() < deadline:
        state = stack.state(thread_id)
        assert state["status"] != "failed", f"session failed: {state['session']['current_stage']}"
        if state["status"] == "complete":
            return thread_id, answered
        if state["paused_at"]:
            assert answered < 8, "the missing-data loop did not end"
            assert stack.answer(thread_id, state["paused_at"], ANSWERS[state["paused_at"]]) == 202
            answered += 1
        time.sleep(3)
    raise AssertionError("the case did not finish")


def test_live_sessions(tmp_path):
    if live_stack.missing() or "AWS_REGION" not in AWS:
        pytest.skip(f"not set: {', '.join(live_stack.missing()) or 'AWS_REGION'}")
    usage_log = tmp_path / "usage.jsonl"
    reports, last_cost = [], 0.0
    with live_stack.Stack(tmp_path, REAL_MODEL="1", LLM_USAGE_LOG=str(usage_log), **AWS) as stack:
        for number in range(1, SESSIONS + 1):
            spent = _spent(usage_log)
            assert spent + last_cost * 1.2 < BUDGET_USD, f"stopping at ${spent:.2f} to stay under ${BUDGET_USD}"
            stack.sign_in_again()
            started = time.time()
            thread_id, answers = _run_case(
                stack, f"Synthetic case {number}: 3 year old boy, fever 4 days, cough and fast breathing 2 days."
            )
            last_cost = _spent(usage_log) - spent
            report = stack.duplicate_rows(thread_id)
            reports.append(report)
            summary = {"session": number, "seconds": round(time.time() - started), "usd": round(last_cost, 2)}
            print(json.dumps({**summary, "answers": answers, **report}), flush=True)

    print(f"total usd: {_spent(usage_log):.2f}", flush=True)
    assert len(reports) == SESSIONS
    assert all(r["status"] == "completed" for r in reports)
    assert all(sum(r["duplicates"].values()) == 0 for r in reports)
    assert all(r["counts"]["final_reports"] == 1 for r in reports)
