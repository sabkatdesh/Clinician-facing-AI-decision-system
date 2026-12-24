import pytest
from langgraph.errors import GraphBubbleUp

from app.config import langfuse_settings
from app.observability import tracing

PHI = "SYNTHETIC-PATIENT-TEXT"


@pytest.fixture(autouse=True)
def _fresh_tracing_state():
    tracing._reset_for_tests()
    yield
    tracing._reset_for_tests()


def _enable_keys(monkeypatch, **extra):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-synthetic")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-synthetic-secret")
    monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example.test")
    for name, value in extra.items():
        monkeypatch.setenv(name, value)


class FakeClient:
    def __init__(self):
        self.flushed = 0

    def flush(self):
        self.flushed += 1


# ── settings ──────────────────────────────────────────────────────


def test_settings_defaults_are_safe():
    settings = langfuse_settings()
    assert settings["public_key"] is None
    assert settings["tracing_enabled"] is True
    assert settings["capture_content"] is False
    assert settings["app_env"] == "production"


def test_settings_are_read_at_call_time(monkeypatch):
    _enable_keys(monkeypatch, LANGFUSE_TRACING_ENABLED="false", APP_ENV="Dev")
    settings = langfuse_settings()
    assert settings["public_key"] == "pk-lf-synthetic"
    assert settings["tracing_enabled"] is False
    assert settings["app_env"] == "dev"


# ── run_config ────────────────────────────────────────────────────


def test_no_keys_means_no_callbacks():
    assert tracing.run_config("thread-1") == {"configurable": {"thread_id": "thread-1"}}


def test_tracing_can_be_switched_off(monkeypatch):
    _enable_keys(monkeypatch, LANGFUSE_TRACING_ENABLED="false")
    monkeypatch.setattr(tracing, "_make_client", lambda *a, **k: pytest.fail("client must not be created"))
    assert "callbacks" not in tracing.run_config("thread-1")


def test_enabled_tracing_adds_a_handler_and_session_metadata(monkeypatch):
    _enable_keys(monkeypatch)
    handler = object()
    monkeypatch.setattr(tracing, "_make_client", lambda settings, mask: FakeClient())
    monkeypatch.setattr(tracing, "_make_handler", lambda settings: handler)
    config = tracing.run_config("thread-42")
    assert config["configurable"] == {"thread_id": "thread-42"}
    assert config["callbacks"] == [handler]
    assert config["metadata"]["langfuse_session_id"] == "thread-42"
    assert "pipeline" in config["metadata"]["langfuse_tags"]


def test_tracing_fails_open_when_the_client_cannot_start(monkeypatch):
    _enable_keys(monkeypatch)
    calls = []

    def broken(settings, mask):
        calls.append(1)
        raise RuntimeError("langfuse is down")

    monkeypatch.setattr(tracing, "_make_client", broken)
    assert tracing.run_config("t") == {"configurable": {"thread_id": "t"}}
    assert tracing.run_config("t") == {"configurable": {"thread_id": "t"}}
    assert calls == [1]  # the failure is remembered, not retried on every call


def test_tracing_fails_open_when_the_handler_cannot_be_built(monkeypatch):
    _enable_keys(monkeypatch)
    monkeypatch.setattr(tracing, "_make_client", lambda settings, mask: FakeClient())

    def broken(settings):
        raise RuntimeError("no handler")

    monkeypatch.setattr(tracing, "_make_handler", broken)
    assert "callbacks" not in tracing.run_config("t")


def test_flush_is_safe_without_a_client_and_flushes_a_client(monkeypatch):
    tracing.flush()  # no client yet: must not raise
    _enable_keys(monkeypatch)
    client = FakeClient()
    monkeypatch.setattr(tracing, "_make_client", lambda settings, mask: client)
    monkeypatch.setattr(tracing, "_make_handler", lambda settings: object())
    tracing.run_config("t")
    tracing.flush()
    assert client.flushed == 1


# ── content policy ────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("capture", "app_env", "expected"),
    [
        ("true", "dev", True),
        ("true", "development", True),
        ("true", "local", True),
        ("true", None, False),
        ("true", "production", False),
        ("true", "staging", False),
        (None, "dev", False),
        ("false", "dev", False),
    ],
)
def test_content_capture_needs_the_flag_and_a_dev_environment(monkeypatch, capture, app_env, expected):
    if capture is not None:
        monkeypatch.setenv("LANGFUSE_CAPTURE_CONTENT", capture)
    if app_env is not None:
        monkeypatch.setenv("APP_ENV", app_env)
    assert tracing.capture_content_enabled() is expected


def test_metadata_only_mask_hides_everything():
    mask = tracing.make_mask(capture_content=False)
    for data in ({"chief_complain": PHI}, f"free text {PHI}", [PHI, 1], 42):
        masked = mask(data=data)
        assert PHI not in str(masked)
        assert masked["redacted"] is True
        assert masked["type"] == type(data).__name__
    assert mask(data=None) is None


def test_capture_mask_keeps_content_but_still_scrubs_secrets(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "synthetic-azure-key-1234567890")
    mask = tracing.make_mask(capture_content=True)
    masked = mask(data={"text": f"{PHI} synthetic-azure-key-1234567890"})
    assert PHI in masked["text"]
    assert "synthetic-azure-key-1234567890" not in str(masked)


def test_client_is_created_with_the_mask_and_keys(monkeypatch):
    import langfuse

    seen = {}

    class FakeLangfuse:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr(langfuse, "Langfuse", FakeLangfuse)
    _enable_keys(monkeypatch)
    tracing._make_client(langfuse_settings(), tracing.make_mask(capture_content=False))
    assert seen["public_key"] == "pk-lf-synthetic"
    assert seen["secret_key"] == "sk-lf-synthetic-secret"
    assert seen["base_url"] == "https://langfuse.example.test"
    assert PHI not in str(seen["mask"](data=PHI))


# ── error text ────────────────────────────────────────────────────


class _Interrupt(GraphBubbleUp):
    pass


def test_error_text_never_reaches_the_trace():
    handler = object.__new__(tracing._handler_class())
    level, message = handler._get_error_level_and_status_message(ValueError(f"parse failed: {PHI}"))
    assert level == "ERROR"
    assert message == "ValueError"


def test_interrupts_stay_visible_but_do_not_leak_the_hitl_payload():
    handler = object.__new__(tracing._handler_class())
    level, message = handler._get_error_level_and_status_message(_Interrupt(f"summary: {PHI}"))
    assert level == "DEFAULT"
    assert message == "_Interrupt"


def test_langfuse_base_url_is_accepted_as_the_host(monkeypatch):
    """Langfuse's own setup page names the variable LANGFUSE_BASE_URL; ignoring it sends keys to the wrong region."""
    from app.config import langfuse_settings

    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://us.example.test")
    assert langfuse_settings()["host"] == "https://us.example.test"
    monkeypatch.setenv("LANGFUSE_HOST", "https://eu.example.test")
    assert langfuse_settings()["host"] == "https://eu.example.test"
