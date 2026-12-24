"""Live, M01 #12: the worker is killed in the middle of a task. Redis redelivers it and no row is written twice."""

import importlib.util
import time
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("live_stack", Path(__file__).with_name("stack.py"))
live_stack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live_stack)

pytestmark = pytest.mark.live


def test_killed_worker_task_is_redelivered_without_duplicates(tmp_path):
    if live_stack.missing():
        pytest.skip(f"not set: {', '.join(live_stack.missing())}")
    env = {"FAKE_CRAG_SLEEP": "20", "FAKE_VISIBILITY_TIMEOUT": "30"}
    with live_stack.Stack(tmp_path, **env) as stack:
        thread_id = stack.start("Synthetic case: fever and cough for 3 days.")
        for pause, payload in (
            ("hitl_1_recommendation_approval", {"approved": True}),
            ("hitl_2_exam_input", {"exam_text": "synthetic: chest clear"}),
            ("hitl_3_diagnosis_approval", {"approved": True}),
        ):
            stack.wait_for(thread_id, pause)
            assert stack.answer(thread_id, pause, payload) == 202
        stack._wait(
            lambda: stack.state(thread_id)["session"]["current_stage"] == "crag_node_attempt_1", 120, "the CRAG step"
        )
        time.sleep(3)
        stack.kill_worker()
        stack.start_worker()

        stack.wait_for(thread_id, "hitl_4_crag_confirmation", seconds=420)
        assert stack.answer(thread_id, "hitl_4_crag_confirmation", {"confirmed": True}) == 202
        stack.wait_for(thread_id, None)
        report = stack.duplicate_rows(thread_id)

    assert report["status"] == "completed"
    assert sum(report["duplicates"].values()) == 0, report
