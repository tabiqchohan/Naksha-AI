import time

from app.auth.auth_utils import get_password_hash
from app.database import SessionLocal
from app.models.user_models import User
from app.services import operational_monitoring as ops


def _admin_headers(client, email: str) -> dict:
    db = SessionLocal()
    try:
        user = db.query(User).filter_by(email=email).first()
        if not user:
            user = User(
                email=email,
                username=email.split("@")[0],
                hashed_password=get_password_hash("pass12345"),
                is_active=True,
                is_admin=True,
                credits=100,
            )
            db.add(user)
            db.commit()
        else:
            user.is_admin = True
            db.commit()
    finally:
        db.close()
    response = client.post("/api/v1/auth/login", data={"username": email, "password": "pass12345"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_metric_catalog_covers_required_operational_areas():
    required_metrics = {
        "api_requests_total",
        "api_5xx_total",
        "generation_attempts_total",
        "generation_success_total",
        "generation_failures_total",
        "validation_failures_total",
        "credit_reservations_total",
        "credit_releases_total",
        "payment_webhook_failures_total",
        "database_up",
        "websocket_auth_failures_total",
        "support_unresolved_issues",
        "business_signups_total",
        "backup_last_success_timestamp",
    }
    assert required_metrics <= set(ops.METRIC_CATALOG)
    areas = {item["area"] for item in ops.METRIC_CATALOG.values()}
    assert {
        "Availability",
        "Generation",
        "Geometry",
        "Payments",
        "Credits",
        "Database",
        "Backend",
        "WebSocket",
        "Support",
        "Business",
    } <= areas


def test_monitor_records_and_sanitizes_labels():
    monitor = ops.OperationalMonitor()
    monitor.increment(
        "validation_failures_total",
        labels={
            "category": "geometry_constraint",
            "operation": "plan_generation",
            "email": "person@example.com",
            "token": "secret-token",
            "project_content": "private plan",
            "user_id": "42",
        },
    )
    snapshot = monitor.snapshot()
    assert snapshot["counters"]["validation_failures_total"] == 1
    labeled = [key for key in snapshot["counters"] if key.startswith("validation_failures_total{")]
    assert len(labeled) == 1
    assert "category=geometry_constraint" in labeled[0]
    assert "operation=plan_generation" in labeled[0]
    assert "person@example.com" not in labeled[0]
    assert "secret-token" not in labeled[0]
    assert "private plan" not in labeled[0]
    assert "user_id" not in labeled[0]


def test_monitor_dedupes_retries():
    monitor = ops.OperationalMonitor()
    assert monitor.increment("generation_attempts_total", dedupe_key="retry-1") is True
    assert monitor.increment("generation_attempts_total", dedupe_key="retry-1") is False
    assert monitor.snapshot()["counters"]["generation_attempts_total"] == 1


def test_alert_evaluator_triggers_generation_payment_and_http_alerts():
    snapshot = {
        "now": time.time(),
        "counters": {
            "api_requests_total": 100,
            "api_5xx_total": 10,
            "generation_attempts_total": 100,
            "generation_failures_total": 30,
            "payment_webhook_failures_total": 1,
        },
        "gauges": {
            "database_up": 1,
            "backup_last_success_timestamp": time.time(),
        },
    }
    alerts = {item["id"]: item for item in ops.evaluate_alerts(snapshot)}
    assert alerts["api_5xx_rate_high"]["triggered"] is True
    assert alerts["generation_failure_rate_high"]["triggered"] is True
    assert alerts["payment_webhook_failure"]["triggered"] is True
    assert alerts["websocket_auth_failure_spike"]["triggered"] is False


def test_alert_evaluator_flags_database_and_missing_backup_evidence():
    snapshot = {
        "now": time.time(),
        "counters": {"api_requests_total": 5},
        "gauges": {"database_up": 0},
    }
    alerts = {item["id"]: item for item in ops.evaluate_alerts(snapshot)}
    assert alerts["database_probe_down"]["triggered"] is True
    assert alerts["backup_evidence_missing_or_stale"]["triggered"] is True
    assert alerts["backup_evidence_missing_or_stale"]["reason"] == "missing_data"


def test_every_alert_has_owner_runbook_response_and_escalation():
    runbooks = {
        "api_outage",
        "generation_provider_timeout",
        "invalid_generated_geometry",
        "stuck_credit_reservation",
        "payment_webhook_inconsistency",
        "database_connection_failure",
        "account_compromise_auth_failure",
        "backup_failure",
        "support_escalation",
    }
    for rule in ops.ALERT_RULES:
        assert rule["owner_role"]
        assert rule["runbook"] in runbooks
        assert rule["recommended_response"]
        assert rule["escalation"]
        assert rule["severity"] in {"critical", "warning"}


def test_credit_metric_helpers_record_reservation_commit_release_and_inconsistency():
    monitor = ops.OperationalMonitor()
    previous = ops.MONITOR
    ops.MONITOR = monitor
    try:
        ops.record_credit_reservation("reserved", "plan_generation")
        ops.record_credit_commit("plan_generation")
        ops.record_credit_release("generation_failed", "plan_generation")
        ops.record_credit_inconsistency("ledger_missing", "plan_generation")
        snapshot = monitor.snapshot()
    finally:
        ops.MONITOR = previous
    assert snapshot["counters"]["credit_reservations_total"] == 1
    assert snapshot["counters"]["credit_commits_total"] == 1
    assert snapshot["counters"]["credit_releases_total"] == 1
    assert snapshot["counters"]["credit_inconsistencies_total"] == 1


def test_health_and_admin_operations_dashboard_expose_metrics(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["database"] == "ok"
    snapshot = ops.MONITOR.snapshot()
    assert snapshot["counters"]["health_checks_total"] >= 1
    assert snapshot["gauges"]["database_up"] == 1

    headers = _admin_headers(client, "m17_ops_admin@example.com")
    dashboard = client.get("/api/v1/admin/operations/dashboard", headers=headers)
    assert dashboard.status_code == 200, dashboard.text
    body = dashboard.json()
    assert body["metric_catalog"]
    assert body["alert_definitions"]
    assert body["business_metrics"]["total_users"] >= 1
    assert body["live_monitoring"] == "NOT VERIFIED"
    assert body["support_operations"] == "NOT VERIFIED"
    assert body["backup_recovery"] == "NOT VERIFIED"


def test_operations_dashboard_requires_admin(client, user):
    response = client.get("/api/v1/admin/operations/dashboard", headers=user["headers"])
    assert response.status_code == 403


def test_generation_success_and_payment_failure_metrics_are_recorded(client, user, plan_factory, monkeypatch):
    ops.MONITOR.reset()
    response = plan_factory(user["headers"])
    assert response.status_code == 200, response.text
    snapshot = ops.MONITOR.snapshot()
    assert snapshot["counters"].get("generation_attempts_total", 0) >= 1
    assert snapshot["counters"].get("generation_success_total", 0) >= 1
    assert snapshot["counters"].get("generation_failures_total", 0) == 0

    monkeypatch.delenv("JAZZCASH_HASH_KEY", raising=False)
    webhook = client.post("/api/v1/payments/webhook/jazzcash", content=b"{}")
    assert webhook.status_code == 503
    snapshot = ops.MONITOR.snapshot()
    assert snapshot["counters"].get("payment_webhook_attempts_total", 0) >= 1
    assert snapshot["counters"].get("payment_webhook_failures_total", 0) >= 1
    assert snapshot["counters"].get("payment_webhook_success_total", 0) == 0
