import pytest
from config.groq_client import make_client


def test_make_client_raises_when_no_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        make_client()


def test_make_client_uses_env(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    assert make_client().api_key == "test-key"
