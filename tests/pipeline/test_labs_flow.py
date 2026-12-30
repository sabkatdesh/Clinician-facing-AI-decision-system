"""Lab results typed by the doctor reach the diagnosis; an unavailable one is never read as absent (M07b)."""

from tests.pipeline.test_diagnosis_flow import COMPLAINT, MISSING, flow, graph  # noqa: F401

LOW_HB = {"test": "hb", "value": 8.2, "unit": "g/dL", "status": "result"}
EXAM = [{"system": "RS", "label": "Wheeze", "status": "absent"}]


def _lab_rows(state):
    return [(i["text"], i["status"]) for i in state["values"]["findings"]["items"] if i["origin"] == "lab"]


def test_result_at_exam_and_as_an_answer(flow):  # noqa: F811
    flow.run(replies=[MISSING])  # sets up the fakes
    graph.get_app.cache_clear()
    graph.run_pipeline("t2", COMPLAINT, session_id="s2", doctor_id="d1", patient_id="p1")
    graph.resume_after_approval("t2", approved=True)
    state = graph.resume_after_exam_input("t2", "", EXAM, labs=[LOW_HB])

    assert _lab_rows(state) == [("Haemoglobin 8.2 g/dL (below the range for age)", "value")]

    first, second = [x["item_id"] for x in state["values"]["missing_items"]]
    answers = [
        {"item_id": first, "status": "value", "result": {"test": "platelets", "value": 90, "unit": "x10^9/L"}},
        {"item_id": second, "status": "not_available"},
    ]
    after = graph.resume_after_missing_data("t2", answers)

    assert _lab_rows(after)[1] == ("Platelet count 90000 /mm3 (below the range for age)", "value")
    texts = [i["text"] for i in after["values"]["findings"]["items"]]
    assert not any("green spots" in t or "blue rash" in t for t in texts if t.startswith("Platelet"))
    assert [i["origin"] for i in after["values"]["findings"]["items"]].count("answer") == 0


def test_not_available(flow):  # noqa: F811
    state = flow.run(replies=[MISSING])
    labs = [{"test": "hb", "status": "not_available"}, {"test": "wbc", "status": "awaiting"}]
    before = state["values"]["findings"]["items"]

    for _ in range(2):
        answers = [{"item_id": x["item_id"], "status": "not_available"} for x in state["values"]["missing_items"]]
        state = graph.resume_after_missing_data("t1", answers, labs=labs)
        if state["paused_at"] != "hitl_3b_missing_data":
            break

    assert state["paused_at"] == "hitl_3_diagnosis_approval"
    assert state["values"]["findings"]["items"] == before


def test_a_later_result_replaces_the_earlier_one():
    merged = graph.merge_labs([LOW_HB, {"test": "wbc", "status": "awaiting"}], [{**LOW_HB, "value": 11.0}])

    assert [(x["test"], x.get("value")) for x in merged] == [("wbc", None), ("hb", 11.0)]
