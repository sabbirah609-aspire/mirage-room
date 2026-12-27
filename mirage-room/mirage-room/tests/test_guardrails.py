import pytest

from mirage_room.config import Settings
from mirage_room.guardrails import GuardrailViolation, check_bind, check_llm_url


@pytest.mark.parametrize("kwargs", [
    {"host": "127.0.0.1"},
    {"host": "localhost"},
    {"host": "192.168.56.10", "lab_mode": True},
    {"host": "0.0.0.0", "in_container": True},
])
def test_safe_binds(kwargs):
    check_bind(Settings(**kwargs))


@pytest.mark.parametrize("kwargs", [
    {"host": "0.0.0.0"},
    {"host": "0.0.0.0", "lab_mode": True},
    {"host": "192.168.56.10"},
    {"host": "8.8.8.8", "lab_mode": True},
])
def test_unsafe_binds(kwargs):
    with pytest.raises(GuardrailViolation):
        check_bind(Settings(**kwargs))


@pytest.mark.parametrize("url", [
    "https://api.example.com", "http://10.0.0.5:11434", "http://localhost.evil.example",
    "file:///etc/passwd",
])
def test_remote_model_urls_are_refused(url):
    with pytest.raises(GuardrailViolation):
        check_llm_url(url)
