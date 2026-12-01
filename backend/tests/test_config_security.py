import os
import pytest
from pydantic import ValidationError
from app.config import Settings


def test_secret_generated_in_non_production_when_missing(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    s = Settings(ENVIRONMENT="development", _env_file=None)
    assert s.SECRET_KEY
    assert len(s.SECRET_KEY) >= 32


def test_secret_preserved_in_non_production(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "dev-secret-0123456789abcdef0123456789abcdef")
    s = Settings(ENVIRONMENT="test", _env_file=None)
    assert s.SECRET_KEY == "dev-secret-0123456789abcdef0123456789abcdef"


def test_production_requires_secret(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError) as exc:
        Settings(ENVIRONMENT="production", _env_file=None)
    assert "SECRET_KEY must be configured when ENVIRONMENT=production" in str(exc.value)


def test_production_rejects_short_secret(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "short-secret")
    with pytest.raises(ValidationError) as exc:
        Settings(ENVIRONMENT="production", _env_file=None)
    assert "SECRET_KEY must be at least 32 characters when ENVIRONMENT=production" in str(exc.value)


def test_production_accepts_valid_secret(monkeypatch):
    valid = "prod-secret-0123456789abcdef0123456789abcdef"
    monkeypatch.setenv("SECRET_KEY", valid)
    s = Settings(ENVIRONMENT="production", _env_file=None)
    assert s.SECRET_KEY == valid
