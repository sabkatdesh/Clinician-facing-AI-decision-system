"""Celery task names are an API (CLAUDE.md). Checked with `ast`; celery_app is never imported (S8)."""

import ast
from pathlib import Path

CELERY_APP = Path(__file__).resolve().parents[2] / "app" / "worker" / "celery_app.py"


def test_task_names_are_unchanged():
    tree = ast.parse(CELERY_APP.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "task":
            for kw in node.keywords:
                if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                    names.add(kw.value.value)
    assert names == {"tasks.run_pipeline_task", "tasks.resume_pipeline_task"}
