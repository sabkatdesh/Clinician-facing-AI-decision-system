"""Self-test of the offline harness (tests/conftest.py)."""

import os
import socket

import dotenv
import pytest

SERVICE_PREFIXES = ("AZURE_", "SUPABASE_", "LANGFUSE_", "LANGSMITH_", "WEAVIATE_", "UPSTASH_", "COHERE_")


def test_public_connection_is_blocked():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        with pytest.raises(Exception, match="network blocked"):
            sock.connect(("93.184.216.34", 80))
    finally:
        sock.close()


def test_connect_ex_is_blocked_too():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        with pytest.raises(Exception, match="network blocked"):
            sock.connect_ex(("93.184.216.34", 80))
    finally:
        sock.close()


def test_loopback_is_allowed():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect(server.getsockname())
    finally:
        client.close()
        server.close()


def test_no_service_env_vars_present():
    leaked = [n for n in os.environ if n.startswith(SERVICE_PREFIXES)]
    assert leaked == []


def test_dotenv_is_a_noop(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("AZURE_OPENAI_API_KEY=synthetic-not-a-real-key\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert dotenv.load_dotenv(env_file) is False
    assert "AZURE_OPENAI_API_KEY" not in os.environ


def test_test_defaults_to_unit_marker(request):
    assert request.node.get_closest_marker("unit") is not None
