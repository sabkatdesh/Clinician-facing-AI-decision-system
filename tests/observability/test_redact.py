from app.observability.redact import REDACTED, known_secret_values, scrub, scrub_text

FAKE_KEY = "synthetic-azure-key-1234567890"
FAKE_JWT = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJzdWIiOiJzeW50aGV0aWMiLCJyb2xlIjoic2VydmljZSJ9."
    "c3ludGhldGljLXNpZ25hdHVyZS12YWx1ZQ"
)


def test_known_secret_values_reads_the_environment(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", FAKE_KEY)
    monkeypatch.setenv("COHERE_API_KEY", "short")  # too short to be treated as a secret
    values = known_secret_values()
    assert FAKE_KEY in values
    assert "short" not in values


def test_exact_secret_values_are_replaced(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", FAKE_KEY)
    assert scrub_text(f"call failed with key {FAKE_KEY} today") == f"call failed with key {REDACTED} today"


def test_connection_string_password_is_removed():
    text = "could not connect to postgresql://postgres.abc:SuperSecret99@db.example.com:5432/postgres"
    cleaned = scrub_text(text)
    assert "SuperSecret99" not in cleaned
    assert "db.example.com" in cleaned


def test_rediss_url_credentials_are_removed():
    cleaned = scrub_text("rediss://default:tokenvalue12345@eu1-example.upstash.io:6379")
    assert "tokenvalue12345" not in cleaned


def test_bearer_token_and_jwt_are_removed():
    cleaned = scrub_text(f"Authorization: Bearer {FAKE_JWT} and again {FAKE_JWT}")
    assert FAKE_JWT not in cleaned
    assert "Bearer" in cleaned


def test_api_key_pairs_are_removed():
    for text in ("api-key: abcdef1234567890", "apikey=abcdef1234567890", "api_key = 'abcdef1234567890'"):
        assert "abcdef1234567890" not in scrub_text(text), text


def test_plain_text_is_left_alone():
    text = "3-year-old with fever for 2 days"
    assert scrub_text(text) == text


def test_scrub_walks_nested_structures(monkeypatch):
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", FAKE_KEY)
    payload = {"a": [f"x {FAKE_KEY}", {"b": (FAKE_KEY, 3)}], "n": 7, "ok": "fine"}
    cleaned = scrub(payload)
    assert FAKE_KEY not in str(cleaned)
    assert cleaned["n"] == 7 and cleaned["ok"] == "fine"
    assert isinstance(cleaned["a"][1]["b"], tuple)


def test_values_under_secret_looking_keys_are_redacted():
    cleaned = scrub({"Authorization": "whatever", "password": "x", "api_key": "y", "name": "visible"})
    assert cleaned["Authorization"] == REDACTED
    assert cleaned["password"] == REDACTED
    assert cleaned["api_key"] == REDACTED
    assert cleaned["name"] == "visible"


def test_count_secret_hits_reports_each_kind(monkeypatch):
    from app.observability.redact import count_secret_hits

    monkeypatch.setenv("AZURE_OPENAI_API_KEY", FAKE_KEY)
    text = f"{FAKE_KEY} {FAKE_JWT} postgresql://u:pw123456@host/db Bearer abc.def"
    hits = count_secret_hits(text)
    assert hits == {"known_secret_values": 1, "jwt": 1, "url_credentials": 1, "bearer_tokens": 1}
    assert sum(count_secret_hits("3-year-old with fever").values()) == 0


def test_any_api_key_variable_is_a_known_secret():
    """A key left in .env for a removed service is still scrubbed (M02)."""
    values = known_secret_values({"OLD_SERVICE_API_KEY": "synthetic-old-key-123456", "APP_ENV": "development"})
    assert values == ["synthetic-old-key-123456"]
