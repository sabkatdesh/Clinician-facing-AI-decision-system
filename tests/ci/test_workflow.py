from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"


def _doc() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_ci_uses_no_secrets():
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")


def test_ci_never_runs_on_pull_request_target():
    assert "pull_request_target" not in WORKFLOW.read_text(encoding="utf-8")


def test_ci_has_read_only_permissions():
    assert _doc()["permissions"] == {"contents": "read"}


def test_ci_runs_on_push_and_pull_request():
    triggers = _doc().get("on") or _doc().get(True)  # PyYAML reads the bare key `on` as True
    assert "push" in triggers and "pull_request" in triggers


def test_ci_runs_lint_offline_tests_and_frontend_typecheck():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "ruff check" in text
    assert 'pytest -m "not live and not eval"' in text
    assert "npm ci" in text
    assert "tsc" in text
    assert set(_doc()["jobs"]) == {"backend", "frontend"}
