"""Live, M01 #20: many synthetic cases in a row through the real API, worker, Redis and database. $0 (fake model)."""

import importlib.util
import json
import os
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("live_stack", Path(__file__).with_name("stack.py"))
live_stack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live_stack)

pytestmark = pytest.mark.live

SESSIONS = int(os.environ.get("SOAK_SESSIONS", "20"))


def test_sessions_in_a_row(tmp_path):
    if live_stack.missing():
        pytest.skip(f"not set: {', '.join(live_stack.missing())}")
    reports = []
    with live_stack.Stack(tmp_path) as stack:
        for number in range(1, SESSIONS + 1):
            loop = number % 4 == 0  # every fourth case goes through the missing-data question
            complaint = f"Synthetic case {number}: fever and cough for 3 days."
            if loop:
                complaint += " SYNTHETIC-NEEDS-DATA"
            thread_id = stack.run_case(complaint, extra_answer="SYNTHETIC-EXTRA-ANSWER" if loop else None)
            report = stack.duplicate_rows(thread_id)
            reports.append(report)
            print(json.dumps({"session": number, **report}), flush=True)

    assert len(reports) == SESSIONS
    assert all(r["status"] == "completed" for r in reports)
    assert all(sum(r["duplicates"].values()) == 0 for r in reports)
    assert all(r["counts"]["final_reports"] == 1 for r in reports)
