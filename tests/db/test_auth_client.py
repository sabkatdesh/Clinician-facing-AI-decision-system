"""S11: signing a doctor in must not touch the shared service-role client."""

from types import SimpleNamespace

import app.db.supabase_db as db


class Client:
    def __init__(self, key):
        self.key = key
        self.header = key
        self.auth = SimpleNamespace(sign_in_with_password=self._sign_in, sign_up=self._sign_in)

    def _sign_in(self, credentials):
        self.header = "doctor-token"  # what supabase-py does to the client that signs in
        return SimpleNamespace()


def test_login_does_not_change_service_client(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "service")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setattr(db, "_client", None)
    created: list[Client] = []
    monkeypatch.setattr(db, "create_client", lambda url, key, options=None: created.append(Client(key)) or created[-1])
    service = db.get_client()

    db.login_doctor("synthetic@example.invalid", "synthetic-password")
    db.signup_doctor("synthetic@example.invalid", "synthetic-password", "Synthetic", "Synthetic")

    assert service.header == "service"
    assert [client.key for client in created] == ["service", "anon", "anon"]
