from app.cards.progress import Job, Progress

ORDER = ["a", "b", "c"]


def jobs(progress):
    return progress.next_step(ORDER)


def test_validator_starts_while_next_is_drafted(tmp_path):
    p = Progress(tmp_path / "p.json")
    assert jobs(p) == [Job("draft", "a")]
    p.record("a", "draft_started")
    assert jobs(p) == []
    p.record("a", "drafted")
    assert jobs(p) == [Job("validate", "a"), Job("draft", "b")]


def test_two_rounds_then_owner(tmp_path):
    p = Progress(tmp_path / "p.json")
    for _ in range(2):
        p.record("a", "drafted")
        p.record("a", "failed")
        assert jobs(p)[0] == Job("fix", "a")
    p.record("a", "drafted")
    p.record("a", "failed")
    assert p.state("a").status == "needs_owner"
    assert jobs(p) == [Job("draft", "b")]


def test_passed_card_is_done(tmp_path):
    p = Progress(tmp_path / "p.json")
    p.record("a", "drafted")
    p.record("a", "validation_started")
    p.record("a", "passed")
    assert p.state("a").status == "ai_checked"
    assert jobs(p) == [Job("draft", "b")]


def test_resume_after_stop(tmp_path):
    p = Progress(tmp_path / "p.json")
    p.record("a", "drafted")
    p.record("a", "validation_started")
    p.record("b", "draft_started")
    again = Progress(tmp_path / "p.json")
    again.reset_running()
    assert jobs(again) == [Job("validate", "a"), Job("draft", "b")]
