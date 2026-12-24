"""E3: only listed origins are allowed, and no credentials."""

from fastapi.testclient import TestClient

import app.api.server as server
from app.config import allowed_origins


def _preflight(origin):
    return TestClient(server.app).options("/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})


def test_listed_origin_is_allowed_without_credentials():
    response = _preflight("http://localhost:5173")

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-credentials" not in response.headers


def test_unknown_origin_is_refused():
    response = _preflight("https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_origins_come_from_env(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example, https://b.example")

    assert allowed_origins() == ["https://a.example", "https://b.example"]
