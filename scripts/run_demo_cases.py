"""Run the synthetic demo cases (eval/datasets/demo_cases) through the API, in memory, up to HITL 3.

    .venv\\Scripts\\python.exe scripts\\run_demo_cases.py                 # fake model: checks the plumbing
    .venv\\Scripts\\python.exe scripts\\run_demo_cases.py --real-model    # paid Bedrock calls, the dev card index

The script plays the doctor for HITL 1 and 2 and answers every follow-up question "cannot check" (or "awaiting").
It never confirms a diagnosis. The expected answers were written by an AI (ADR 0023): this is a demonstration,
not an accuracy measurement.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "eval" / "datasets" / "demo_cases" / "cases.json"


def wait(client, thread_id: str) -> dict:
    """The state once the graph has stopped. The API says "running" from the moment an answer is accepted."""
    for _ in range(600):
        state = client.get(f"/pipeline/state/{thread_id}").json()
        if state["status"] != "running":
            return state
        time.sleep(1)
    raise TimeoutError(thread_id)


def send(client, thread_id: str, resume_type: str, payload: dict) -> None:
    reply = client.post(f"/pipeline/resume/{thread_id}", json={"resume_type": resume_type, "payload": payload})
    if reply.status_code != 202:
        raise RuntimeError(f"{resume_type}: {reply.status_code} {reply.json().get('detail')}")


def run(client, case: dict) -> dict:
    started = time.monotonic()
    reply = client.post("/pipeline/start", json={"chief_complain": case["chief_complain"], "intake": case["intake"]})
    reply.raise_for_status()
    thread_id = reply.json()["thread_id"]
    state = wait(client, thread_id)
    out = {"id": case["id"], "path": [], "questions": [], "parked": False}
    awaiting = {lab["test"] for lab in case["labs"] if lab["status"] == "awaiting"}

    while state["status"] == "paused" and state["paused_at"] != "hitl_3_diagnosis_approval":
        paused = state["paused_at"]
        out["path"].append(paused)
        if paused.startswith("hitl_1"):
            send(client, thread_id, "hitl_1_recommendation_approval", {"approved": True})
        elif paused.startswith("hitl_2"):
            send(client, thread_id, "hitl_2_exam_input", {"exam_findings": case["exam_findings"], "labs": case["labs"]})
        else:
            items = state["values"].get("missing_items") or []
            out["questions"] += [{"field": i.get("field"), "text": i.get("question") or i.get("text")} for i in items]
            answers = [{"item_id": i["item_id"], "status": "not_available"} for i in items]
            if awaiting and not out["parked"] and answers:
                draft = [{**answers[0], "status": "awaiting"}, *answers[1:]]
                send(client, thread_id, "hitl_3b_await_report", {"answers": draft})
                out["parked"] = True
            send(client, thread_id, "hitl_3b_missing_data", {"answers": answers})
        state = wait(client, thread_id)

    values = state.get("values") or {}
    out.update(
        status=state["status"],
        paused_at=state.get("paused_at"),
        error=state.get("error"),
        seconds=round(time.monotonic() - started),
        differential=values.get("differential"),
        confidence=values.get("confidence"),
        findings=values.get("findings"),
        recommendation=values.get("recommendation") or values.get("exam_recommendation"),
        expected=case["expected"],
    )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--real-model", action="store_true", help="paid Bedrock calls and the dev card index")
    parser.add_argument("--only", help="one case id")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "eval" / "demo-cases.json")
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT / "scripts"))
    import e2e_server
    from fastapi.testclient import TestClient

    client = TestClient(e2e_server.build(args.real_model))
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    results = []
    for case in [c for c in cases if args.only in (None, c["id"])]:
        try:
            result = run(client, case)
        except Exception as exc:  # one broken case must not hide the others
            result = {"id": case["id"], "status": "script_error", "error": f"{type(exc).__name__}: {exc}"}
        results.append(result)
        ranked = (result.get("differential") or {}).get("ranked") or []
        print(
            result["id"],
            result["status"],
            result.get("paused_at"),
            f"{result.get('seconds')}s",
            "expected=" + case["expected"]["diagnosis"],
            "got=" + ",".join(d["slug"] for d in ranked[:4]),
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
