import asyncio

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_m12_health_reports_request_id_and_db(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert res.headers.get("x-request-id")


def test_m12_request_size_limit_returns_413(client):
    old = settings.MAX_REQUEST_BODY_BYTES
    settings.MAX_REQUEST_BODY_BYTES = 64
    try:
        res = client.post("/api/v1/auth/login", data={"username": "u", "password": "p"}, headers={"content-length": "999"})
        assert res.status_code == 413
        assert res.json()["detail"] == "Request body too large."
    finally:
        settings.MAX_REQUEST_BODY_BYTES = old


def test_m12_validation_error_sanitized(client):
    res = client.post("/api/v1/auth/register", json={"email": "bad", "username": "x"})
    assert res.status_code == 422
    body = res.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "detail" in body


def test_m12_cors_rejects_unrelated_origin(client):
    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") is None


def test_m12_cors_allows_configured_origin(client):
    res = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_m12_ai_orchestration_falls_back_on_timeout(monkeypatch):
    from app.models.schemas import GeneratePlanRequest
    from app.services.ai_orchestration import RequirementsInterpreter, BriefSource

    interp = RequirementsInterpreter()
    async def slow_call(*args, **kwargs):
        await asyncio.sleep(0.05)
        raise AssertionError("should not be called after timeout")
    async def timeout_deadline(*args, **kwargs):
        raise asyncio.TimeoutError()
    monkeypatch.setattr(interp, "_provider_chain", lambda *_: ["gemini"])
    monkeypatch.setattr(interp, "_call_with_deadline", timeout_deadline)

    req = GeneratePlanRequest(prompt="3 bed house", plot_width=25, plot_length=45, building_type="house")
    result = asyncio.run(interp.interpret(req))
    assert result.source in {BriefSource.fallback, BriefSource.deterministic}
    assert result.brief.plot_width > 0
    assert any(a.get("reason") == "TimeoutError" for a in result.attempts)
