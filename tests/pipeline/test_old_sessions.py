"""Work started before M07a still finishes: text-only exam, no intake, an old queued task."""

import inspect

from app.worker.celery_app import resume_pipeline_task, run_pipeline_task
from tests.pipeline.test_diagnosis_flow import EXAM, flow, graph  # noqa: F401


def test_text_only_exam_reaches_hitl_3(flow):  # noqa: F811
    state = flow.run()

    assert state["paused_at"] == "hitl_3_diagnosis_approval"
    assert state["values"]["systemic_examination_text"] == EXAM
    assert state["values"]["intake"] is None


def test_old_queued_tasks_still_bind():
    old_start = dict(thread_id="t", chief_complain="c", doctor_id="d", session_id="s", patient_id="p")
    inspect.signature(run_pipeline_task.run).bind(**old_start)
    old_resume = {**old_start, "resume_type": "hitl_2_exam_input", "payload": {}, "hitl_log_id": ""}
    del old_resume["chief_complain"]
    inspect.signature(resume_pipeline_task.run).bind(**old_resume)
