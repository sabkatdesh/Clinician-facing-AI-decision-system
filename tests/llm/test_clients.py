"""The model aliases are one lazy Bedrock client (ADR 0013). No network: nothing is invoked for real."""

import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate

from app.llm import clients

ALIASES = ("GPT_OSS_120B", "GPT_OSS_20B", "LLAMA_3_70B", "LLAMA_4_SCOUT")


class FakeModel:
    def __init__(self):
        self.calls = 0

    def invoke(self, value, config=None):
        self.calls += 1
        return AIMessage(content="ok", usage_metadata={"input_tokens": 11, "output_tokens": 7, "total_tokens": 18})


@pytest.fixture(autouse=True)
def _fresh_client():
    clients.get_llm.cache_clear()
    yield
    clients.get_llm.cache_clear()


@pytest.fixture
def fake_model(monkeypatch):
    built = []
    model = FakeModel()

    def build(settings):
        built.append(settings)
        return model

    monkeypatch.setattr(clients, "_build_llm", build)
    return built, model


def test_aliases_resolve_to_one_lazy_client(fake_model):
    built, model = fake_model
    assert built == []  # importing the module built nothing
    for name in ALIASES:
        chain = PromptTemplate.from_template("say {x}") | getattr(clients, name)
        assert chain.invoke({"x": "hi"}).content == "ok"
    assert len(built) == 1
    assert model.calls == len(ALIASES)


def test_timeouts_and_max_tokens_are_set(monkeypatch):
    llm = clients.get_llm()
    assert llm.model_id == "us.anthropic.claude-sonnet-4-6"
    assert llm.max_tokens == 16000
    config = llm.client.meta.config
    assert (config.connect_timeout, config.read_timeout) == (10, 180)
    assert config.retries["total_max_attempts"] == 2
    assert llm.client.meta.region_name == "us-east-1"


def test_model_id_and_region_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("BEDROCK_MODEL_ID", "global.anthropic.claude-sonnet-4-6")
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    llm = clients.get_llm()
    assert llm.model_id == "global.anthropic.claude-sonnet-4-6"
    assert llm.client.meta.region_name == "us-west-2"


def test_token_usage_is_logged_without_any_content(fake_model, monkeypatch, tmp_path):
    usage_log = tmp_path / "usage.jsonl"
    monkeypatch.setenv("LLM_USAGE_LOG", str(usage_log))
    clients.GPT_OSS_20B.invoke("SYNTHETIC-CLINICAL-TEXT")
    text = usage_log.read_text(encoding="utf-8")
    row = json.loads(text)
    assert (row["input_tokens"], row["output_tokens"]) == (11, 7)
    assert "SYNTHETIC-CLINICAL-TEXT" not in text and '"ok"' not in text
