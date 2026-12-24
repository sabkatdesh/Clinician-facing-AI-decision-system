"""A token that cannot be checked is not a bad token: only a refusal signs the doctor out (M01). Synthetic data."""

import asyncio
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException
from supabase_auth.errors import AuthApiError, AuthRetryableError

import app.api.server as server


def _status_for(monkeypatch, error: Exception) -> int:
    def get_user(_token):
        raise error

    monkeypatch.setattr(server, "_get_anon_client", lambda: SimpleNamespace(auth=SimpleNamespace(get_user=get_user)))
    with pytest.raises(HTTPException) as caught:
        asyncio.run(server.get_current_doctor("Bearer synthetic"))
    return caught.value.status_code


@pytest.mark.parametrize(
    "error",
    [
        AuthRetryableError("synthetic", 0),
        httpx.ConnectError("synthetic"),
        httpx.ReadTimeout("synthetic"),
        AuthApiError("synthetic", 500, None),
        AuthApiError("synthetic", 429, None),
    ],
)
def test_unreachable_auth_service_is_503(monkeypatch, error):
    assert _status_for(monkeypatch, error) == 503


@pytest.mark.parametrize("error", [AuthApiError("synthetic", 401, None), AuthApiError("synthetic", 403, None)])
def test_refused_token_is_401(monkeypatch, error):
    assert _status_for(monkeypatch, error) == 401
