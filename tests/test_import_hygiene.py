"""Static check: no offline test file imports a module with import-time side effects (S8).

The offline harness also fails at runtime (conftest.py), but this names the culprit file.
"""

import ast
from pathlib import Path

FORBIDDEN = {
    "app.pipeline.graph",
    "app.pipeline.crag",
    "app.db.supabase_db",
    "app.api.server",
    "app.worker.celery_app",
    "app.llm.clients",
    "app.llm.prompts",
    "app.retrieval.chapters",
}
TESTS_DIR = Path(__file__).parent


def _imported_modules(tree: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
            found.update(f"{node.module}.{alias.name}" for alias in node.names)
    return found


def _is_live_module(tree: ast.Module) -> bool:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "pytestmark" for t in node.targets):
            return "live" in ast.dump(node.value) or "integration" in ast.dump(node.value)
    return False


def test_no_test_imports_a_side_effect_module():
    offenders = {}
    for path in TESTS_DIR.rglob("test_*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if _is_live_module(tree):
            continue
        bad = sorted(_imported_modules(tree) & FORBIDDEN)
        if bad:
            offenders[str(path.relative_to(TESTS_DIR))] = bad
    assert offenders == {}


def test_forbidden_list_matches_modules_that_exist():
    root = TESTS_DIR.parent
    for module in FORBIDDEN:
        assert (root / (module.replace(".", "/") + ".py")).exists(), module
