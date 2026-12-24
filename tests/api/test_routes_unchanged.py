"""The API surface is a contract (CLAUDE.md)."""

from app.api.server import app

EXPECTED = {
    ("GET", "/"),
    ("GET", "/auth/me"),
    ("GET", "/health"),
    ("GET", "/patients"),
    ("GET", "/patients/{patient_id}"),
    ("GET", "/patients/{patient_id}/reports"),
    ("GET", "/pipeline/state/{thread_id}"),
    ("GET", "/sessions"),
    ("GET", "/sessions/{thread_id}"),
    ("POST", "/auth/login"),
    ("POST", "/auth/signup"),
    ("POST", "/pipeline/resume/{thread_id}"),
    ("POST", "/pipeline/start"),
    ("DELETE", "/patients/{patient_id}"),
    ("DELETE", "/sessions/{thread_id}"),
}


def test_routes_are_unchanged():
    routes = {(method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item}

    assert routes == EXPECTED
