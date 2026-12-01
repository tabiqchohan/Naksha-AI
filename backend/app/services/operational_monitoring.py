import re
import threading
import time
from collections import defaultdict
from typing import Any, Dict, List, Mapping, Optional


SENSITIVE_LABEL_KEYS = {
    "email",
    "password",
    "token",
    "access_token",
    "authorization",
    "secret",
    "api_key",
    "project",
    "project_id",
    "prompt",
    "content",
    "payload",
    "address",
    "ip",
    "user_id",
    "username",
}

SAFE_LABEL_KEYS = {
    "area",
    "operation",
    "reason",
    "status",
    "category",
    "provider",
    "method",
    "environment",
    "severity",
    "event",
    "outcome",
}

METRIC_CATALOG: Dict[str, Dict[str, str]] = {
    "api_requests_total": {
        "area": "Availability",
        "description": "All API requests observed by the backend middleware.",
        "calculation": "Increment once per completed HTTP request.",
    },
    "api_5xx_total": {
        "area": "Backend",
        "description": "API responses with HTTP status 500-599.",
        "calculation": "Increment once per request when response status is 5xx.",
    },
    "api_4xx_total": {
        "area": "Backend",
        "description": "API responses with HTTP status 400-499.",
        "calculation": "Increment once per request when response status is 4xx.",
    },
    "api_latency_ms_sum": {
        "area": "Backend",
        "description": "Sum of measured API request durations in milliseconds.",
        "calculation": "Add elapsed milliseconds for each completed request.",
    },
    "api_latency_ms_count": {
        "area": "Backend",
        "description": "Number of measured API request durations.",
        "calculation": "Increment once per completed request with timing.",
    },
    "health_checks_total": {
        "area": "Availability",
        "description": "Health endpoint checks performed.",
        "calculation": "Increment once per /health call.",
    },
    "health_db_failures_total": {
        "area": "Database",
        "description": "Health checks where the database probe failed.",
        "calculation": "Increment once when SELECT 1 fails.",
    },
    "database_up": {
        "area": "Database",
        "description": "Latest database probe result.",
        "calculation": "Gauge: 1 when the latest database probe succeeded, 0 otherwise.",
    },
    "generation_attempts_total": {
        "area": "Generation",
        "description": "Attempted plan generation requests, including retries.",
        "calculation": "Increment once per generation endpoint invocation before work begins.",
    },
    "generation_success_total": {
        "area": "Generation",
        "description": "Generation requests that returned a completed plan.",
        "calculation": "Increment once only after a successful generation response is prepared.",
    },
    "generation_failures_total": {
        "area": "Generation",
        "description": "Generation requests that did not complete successfully.",
        "calculation": "Increment once per failed request with a sanitized reason label; never counted as success.",
    },
    "validation_failures_total": {
        "area": "Geometry",
        "description": "Geometry, plan, or CBM validation failures by category.",
        "calculation": "Increment once per validation rejection with a category label.",
    },
    "export_failures_total": {
        "area": "Generation",
        "description": "PDF or DXF export failures.",
        "calculation": "Increment once per failed export request with export type and reason.",
    },
    "credit_reservations_total": {
        "area": "Credits",
        "description": "Credit reservation outcomes.",
        "calculation": "Increment per reservation result with status and operation labels.",
    },
    "credit_reservation_failures_total": {
        "area": "Credits",
        "description": "Credit reservation rejections by sanitized reason.",
        "calculation": "Increment once per rejected reservation.",
    },
    "credit_commits_total": {
        "area": "Credits",
        "description": "Reservations committed to completed usage.",
        "calculation": "Increment once per reserved usage moved to completed.",
    },
    "credit_commit_skipped_total": {
        "area": "Credits",
        "description": "Commit attempts that could not transition a reservation.",
        "calculation": "Increment when commit is called for missing or non-reserved usage.",
    },
    "credit_releases_total": {
        "area": "Credits",
        "description": "Reservations released and refunded.",
        "calculation": "Increment once per reserved usage moved to released with reason.",
    },
    "credit_release_skipped_total": {
        "area": "Credits",
        "description": "Release attempts that could not transition a reservation.",
        "calculation": "Increment when release is called for missing or non-reserved usage.",
    },
    "credit_inconsistencies_total": {
        "area": "Credits",
        "description": "Credit accounting inconsistencies requiring investigation.",
        "calculation": "Increment when expected usage or ledger records are missing or contradictory.",
    },
    "payment_webhook_attempts_total": {
        "area": "Payments",
        "description": "Payment webhook requests by provider.",
        "calculation": "Increment once per webhook invocation before provider verification.",
    },
    "payment_webhook_success_total": {
        "area": "Payments",
        "description": "Webhook requests processed successfully.",
        "calculation": "Increment once when a webhook returns processed=true.",
    },
    "payment_webhook_failures_total": {
        "area": "Payments",
        "description": "Webhook requests rejected or not processed.",
        "calculation": "Increment once per webhook failure with sanitized reason.",
    },
    "payment_webhook_duplicates_total": {
        "area": "Payments",
        "description": "Webhook events recognized as duplicates.",
        "calculation": "Increment once per duplicate event; duplicates are not counted as new successes.",
    },
    "websocket_connections_total": {
        "area": "WebSocket",
        "description": "Authenticated collaboration WebSocket connections.",
        "calculation": "Increment once after authentication and project authorization succeed.",
    },
    "websocket_auth_failures_total": {
        "area": "WebSocket",
        "description": "Collaboration WebSocket authentication or authorization failures.",
        "calculation": "Increment once per rejected connection with a sanitized reason.",
    },
    "websocket_errors_total": {
        "area": "WebSocket",
        "description": "Unexpected collaboration WebSocket errors.",
        "calculation": "Increment once per unexpected error outside normal disconnect.",
    },
    "business_signups_total": {
        "area": "Business",
        "description": "Successfully registered accounts.",
        "calculation": "Increment once after a new user record commits.",
    },
    "business_generation_success_total": {
        "area": "Business",
        "description": "Successful generation operations for business reporting.",
        "calculation": "Same event as generation_success_total; use either metric, not both, in reports.",
    },
    "support_unresolved_issues": {
        "area": "Support",
        "description": "Open unresolved support issues reported by the owner-configured channel.",
        "calculation": "Gauge updated from support tooling; NOT VERIFIED until a channel exists.",
    },
    "backup_last_success_timestamp": {
        "area": "Database",
        "description": "Unix timestamp of the latest verified successful backup.",
        "calculation": "Gauge set only from reproducible backup evidence.",
    },
    "backup_failures_total": {
        "area": "Database",
        "description": "Backup jobs or verification checks that failed.",
        "calculation": "Increment once per failed backup job or verification.",
    },
    "backup_verified_total": {
        "area": "Database",
        "description": "Backups with reproducible verification evidence.",
        "calculation": "Increment once per verified backup artifact.",
    },
}


ALERT_RULES: List[Dict[str, Any]] = [
    {
        "id": "database_probe_down",
        "name": "Database probe failing",
        "metric": "database_up",
        "mode": "gauge_zero",
        "threshold": 0,
        "severity": "critical",
        "owner_role": "Platform On-Call",
        "runbook": "database_connection_failure",
        "recommended_response": "Check Render service status, database connectivity, connection pool, and recent errors. Preserve logs and request IDs.",
        "escalation": "Escalate to Database/Platform Owner if not recovered within 15 minutes.",
    },
    {
        "id": "health_db_failure_streak",
        "name": "Repeated health database failures",
        "metric": "health_db_failures_total",
        "mode": "count",
        "threshold": 3,
        "severity": "critical",
        "owner_role": "Platform On-Call",
        "runbook": "database_connection_failure",
        "recommended_response": "Confirm database health, inspect pool exhaustion, and avoid restarts until data integrity risk is assessed.",
        "escalation": "Escalate to Database/Platform Owner immediately.",
    },
    {
        "id": "api_5xx_rate_high",
        "name": "API 5xx rate above threshold",
        "mode": "ratio",
        "numerator": "api_5xx_total",
        "denominator": "api_requests_total",
        "threshold": 0.05,
        "min_samples": 20,
        "severity": "critical",
        "owner_role": "Platform On-Call",
        "runbook": "api_outage",
        "recommended_response": "Correlate request IDs, recent deploys, and dependency health. Roll back only with owner approval.",
        "escalation": "Escalate to Incident Commander after 15 minutes or if user-facing impact is confirmed.",
    },
    {
        "id": "api_latency_average_high",
        "name": "API average latency above threshold",
        "mode": "average",
        "numerator": "api_latency_ms_sum",
        "denominator": "api_latency_ms_count",
        "threshold": 2000,
        "min_samples": 20,
        "severity": "warning",
        "owner_role": "Platform On-Call",
        "runbook": "api_outage",
        "recommended_response": "Check database pool, AI provider latency, and host resources before making changes.",
        "escalation": "Escalate to Platform Owner if latency remains elevated for 30 minutes.",
    },
    {
        "id": "generation_failure_rate_high",
        "name": "Generation failure rate above threshold",
        "mode": "ratio",
        "numerator": "generation_failures_total",
        "denominator": "generation_attempts_total",
        "threshold": 0.25,
        "min_samples": 20,
        "severity": "critical",
        "owner_role": "Generation/Quality On-Call",
        "runbook": "generation_provider_timeout",
        "recommended_response": "Check AI provider status, validation failure categories, and credit releases. Do not mark failed generations as successful.",
        "escalation": "Escalate to AI/Generation Owner if failure rate stays above threshold for 15 minutes.",
    },
    {
        "id": "validation_failure_spike",
        "name": "Validation failure spike",
        "metric": "validation_failures_total",
        "mode": "count",
        "threshold": 20,
        "severity": "warning",
        "owner_role": "Generation/Quality On-Call",
        "runbook": "invalid_generated_geometry",
        "recommended_response": "Review validation categories and affected request IDs. Preserve sanitized examples without project content.",
        "escalation": "Escalate to Quality Owner if failures affect multiple users or a new release.",
    },
    {
        "id": "payment_webhook_failure",
        "name": "Payment webhook failure",
        "metric": "payment_webhook_failures_total",
        "mode": "count",
        "threshold": 1,
        "severity": "critical",
        "owner_role": "Payments On-Call",
        "runbook": "payment_webhook_inconsistency",
        "recommended_response": "Verify provider signature, transaction reference, amount/currency, and idempotency. Do not manually credit without ledger review.",
        "escalation": "Escalate to Payments Owner and Finance Owner.",
    },
    {
        "id": "credit_reservation_failure",
        "name": "Credit reservation failures",
        "metric": "credit_reservation_failures_total",
        "mode": "count",
        "threshold": 3,
        "severity": "critical",
        "owner_role": "Platform On-Call",
        "runbook": "stuck_credit_reservation",
        "recommended_response": "Inspect CreditUsage and CreditLedger consistency; verify no negative balances or double refunds.",
        "escalation": "Escalate to Credits/Finance Owner if balances are inconsistent.",
    },
    {
        "id": "credit_inconsistency",
        "name": "Credit accounting inconsistency",
        "metric": "credit_inconsistencies_total",
        "mode": "count",
        "threshold": 1,
        "severity": "critical",
        "owner_role": "Credits/Finance Owner",
        "runbook": "stuck_credit_reservation",
        "recommended_response": "Stop automated remediation and preserve ledger evidence. Use compensating entries only after approval.",
        "escalation": "Escalate immediately to Finance Owner and Platform Owner.",
    },
    {
        "id": "websocket_auth_failure_spike",
        "name": "WebSocket authentication failure spike",
        "metric": "websocket_auth_failures_total",
        "mode": "count",
        "threshold": 10,
        "severity": "warning",
        "owner_role": "Security On-Call",
        "runbook": "account_compromise_auth_failure",
        "recommended_response": "Check for token misuse, expired sessions, or authorization regressions. Preserve sanitized request metadata.",
        "escalation": "Escalate to Security Owner if suspected account compromise or coordinated abuse.",
    },
    {
        "id": "support_backlog_high",
        "name": "Support backlog above threshold",
        "metric": "support_unresolved_issues",
        "mode": "gauge_above",
        "threshold": 10,
        "severity": "warning",
        "owner_role": "Support Lead",
        "runbook": "support_escalation",
        "recommended_response": "Triage unresolved issues by severity and age; confirm support channel and SLA are operational.",
        "escalation": "Escalate to Operations Owner if backlog persists or channel is NOT VERIFIED.",
    },
    {
        "id": "backup_evidence_missing_or_stale",
        "name": "Backup evidence missing or stale",
        "metric": "backup_last_success_timestamp",
        "mode": "age_hours",
        "threshold": 25,
        "missing_triggers": True,
        "severity": "critical",
        "owner_role": "Data/Platform Owner",
        "runbook": "backup_failure",
        "recommended_response": "Confirm provider backup configuration and verified restore evidence. Never restore over production.",
        "escalation": "Escalate to Data Owner; mark production backup recovery NOT VERIFIED until evidence exists.",
    },
    {
        "id": "backup_failure",
        "name": "Backup job or verification failure",
        "metric": "backup_failures_total",
        "mode": "count",
        "threshold": 1,
        "severity": "critical",
        "owner_role": "Data/Platform Owner",
        "runbook": "backup_failure",
        "recommended_response": "Inspect provider backup status and preserve failure details. Do not attempt destructive restore.",
        "escalation": "Escalate to Data Owner and Platform Owner.",
    },
]


def _sanitize_value(value: Any, limit: int = 80) -> str:
    text = str(value)
    text = re.sub(r"[^A-Za-z0-9_.:-]+", "_", text)
    return text[:limit].strip("_") or "unknown"


def sanitize_labels(labels: Optional[Mapping[str, Any]]) -> Dict[str, str]:
    if not labels:
        return {}
    cleaned: Dict[str, str] = {}
    for key, value in labels.items():
        key_text = str(key).strip().lower()
        if key_text in SENSITIVE_LABEL_KEYS or key_text not in SAFE_LABEL_KEYS:
            continue
        cleaned[key_text] = _sanitize_value(value)
    return cleaned


def metric_key(name: str, labels: Optional[Mapping[str, Any]] = None) -> str:
    clean = sanitize_labels(labels)
    if not clean:
        return name
    suffix = ",".join(f"{key}={value}" for key, value in sorted(clean.items()))
    return f"{name}{{{suffix}}}"


class OperationalMonitor:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = time.time()
        self._counters: Dict[str, float] = defaultdict(float)
        self._gauges: Dict[str, float] = {}
        self._dedupe: Dict[str, float] = {}
        self._dedupe_ttl_seconds = 900

    def increment(
        self,
        name: str,
        value: float = 1,
        labels: Optional[Mapping[str, Any]] = None,
        dedupe_key: Optional[str] = None,
    ) -> bool:
        if dedupe_key:
            now = time.time()
            with self._lock:
                last_seen = self._dedupe.get(dedupe_key)
                if last_seen is not None and now - last_seen < self._dedupe_ttl_seconds:
                    return False
                self._dedupe[dedupe_key] = now
                if len(self._dedupe) > 5000:
                    cutoff = now - self._dedupe_ttl_seconds
                    for key, seen in list(self._dedupe.items()):
                        if seen < cutoff:
                            self._dedupe.pop(key, None)
        with self._lock:
            self._counters[name] += value
            labeled = metric_key(name, labels)
            if labeled != name:
                self._counters[labeled] += value
        return True

    def set_gauge(self, name: str, value: float, labels: Optional[Mapping[str, Any]] = None) -> None:
        with self._lock:
            self._gauges[name] = value
            labeled = metric_key(name, labels)
            if labeled != name:
                self._gauges[labeled] = value

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            counters = dict(self._counters)
            gauges = dict(self._gauges)
            started_at = self._started_at
        result = {
            "started_at": started_at,
            "now": now,
            "uptime_seconds": round(max(0.0, now - started_at), 2),
            "counters": counters,
            "gauges": gauges,
        }
        result["alerts"] = evaluate_alerts(result)
        result["active_alerts"] = [item for item in result["alerts"] if item["triggered"]]
        return result

    def reset(self) -> None:
        with self._lock:
            self._started_at = time.time()
            self._counters = defaultdict(float)
            self._gauges = {}
            self._dedupe = {}


MONITOR = OperationalMonitor()


def snapshot() -> Dict[str, Any]:
    return MONITOR.snapshot()


def reset() -> None:
    MONITOR.reset()


def _counter(snapshot: Mapping[str, Any], name: str) -> float:
    return float(snapshot.get("counters", {}).get(name, 0) or 0)


def _gauge(snapshot: Mapping[str, Any], name: str) -> Optional[float]:
    value = snapshot.get("gauges", {}).get(name)
    return None if value is None else float(value)


def _rule_value(snapshot: Mapping[str, Any], rule: Mapping[str, Any]) -> tuple[Optional[float], float]:
    mode = rule.get("mode", "count")
    if mode == "ratio":
        numerator = _counter(snapshot, str(rule["numerator"]))
        denominator = _counter(snapshot, str(rule["denominator"]))
        observed = numerator / denominator if denominator else 0.0
        return observed, denominator
    if mode == "average":
        numerator = _counter(snapshot, str(rule["numerator"]))
        denominator = _counter(snapshot, str(rule["denominator"]))
        observed = numerator / denominator if denominator else 0.0
        return observed, denominator
    if mode in {"gauge_zero", "gauge_above"}:
        return _gauge(snapshot, str(rule["metric"])), 1.0
    if mode == "age_hours":
        timestamp = _gauge(snapshot, str(rule["metric"]))
        if timestamp is None:
            return None, 0.0
        now = float(snapshot.get("now", time.time()))
        return max(0.0, (now - timestamp) / 3600.0), 1.0
    return _counter(snapshot, str(rule["metric"])), _counter(snapshot, str(rule["metric"]))


def evaluate_alerts(snapshot: Mapping[str, Any]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for rule in ALERT_RULES:
        observed, sample = _rule_value(snapshot, rule)
        mode = rule.get("mode", "count")
        threshold = float(rule.get("threshold", 0))
        triggered = False
        reason = "ok"
        if observed is None:
            triggered = bool(rule.get("missing_triggers", False))
            reason = "missing_data" if triggered else "no_data"
        elif mode == "gauge_zero":
            triggered = observed <= threshold
            reason = "gauge_zero" if triggered else "ok"
        elif mode == "gauge_above":
            triggered = observed > threshold
            reason = "gauge_above_threshold" if triggered else "ok"
        elif mode in {"ratio", "average"}:
            min_samples = float(rule.get("min_samples", 1))
            triggered = sample >= min_samples and observed > threshold
            reason = "above_threshold" if triggered else ("insufficient_samples" if sample < min_samples else "ok")
        else:
            triggered = observed >= threshold if threshold > 0 else observed > 0
            reason = "above_threshold" if triggered else "ok"
        results.append(
            {
                "id": rule["id"],
                "name": rule["name"],
                "severity": rule["severity"],
                "owner_role": rule["owner_role"],
                "runbook": rule["runbook"],
                "metric": rule.get("metric") or f"{rule.get('numerator')}/{rule.get('denominator')}",
                "mode": mode,
                "threshold": threshold,
                "observed": None if observed is None else round(observed, 4),
                "sample": round(sample, 4),
                "triggered": triggered,
                "status": "firing" if triggered else "ok",
                "reason": reason,
                "recommended_response": rule["recommended_response"],
                "escalation": rule["escalation"],
            }
        )
    return results


def record_http_request(status_code: int, duration_ms: float) -> None:
    MONITOR.increment("api_requests_total")
    if status_code >= 500:
        MONITOR.increment("api_5xx_total")
    elif status_code >= 400:
        MONITOR.increment("api_4xx_total")
    MONITOR.increment("api_latency_ms_sum", value=max(0.0, float(duration_ms)))
    MONITOR.increment("api_latency_ms_count")


def record_health(database_ok: bool) -> None:
    MONITOR.increment("health_checks_total")
    MONITOR.set_gauge("database_up", 1 if database_ok else 0)
    if not database_ok:
        MONITOR.increment("health_db_failures_total")


def record_generation_attempt(operation: str = "plan_generation") -> None:
    MONITOR.increment("generation_attempts_total", labels={"operation": operation})


def record_generation_success(operation: str = "plan_generation") -> None:
    MONITOR.increment("generation_success_total", labels={"operation": operation})
    MONITOR.increment("business_generation_success_total", labels={"operation": operation})


def record_generation_failure(reason: str, operation: str = "plan_generation") -> None:
    MONITOR.increment("generation_failures_total", labels={"reason": reason, "operation": operation})


def record_validation_failure(category: str, operation: str = "plan_generation") -> None:
    MONITOR.increment("validation_failures_total", labels={"category": category, "operation": operation})


def record_export_failure(export_type: str, reason: str = "error") -> None:
    MONITOR.increment("export_failures_total", labels={"operation": export_type, "reason": reason})


def record_credit_reservation(status: str, operation: str) -> None:
    MONITOR.increment("credit_reservations_total", labels={"status": status, "operation": operation})


def record_credit_reservation_failure(reason: str, operation: str) -> None:
    MONITOR.increment("credit_reservation_failures_total", labels={"reason": reason, "operation": operation})


def record_credit_commit(operation: str) -> None:
    MONITOR.increment("credit_commits_total", labels={"operation": operation})


def record_credit_commit_skipped(reason: str, operation: str = "unknown") -> None:
    MONITOR.increment("credit_commit_skipped_total", labels={"reason": reason, "operation": operation})


def record_credit_release(reason: str, operation: str) -> None:
    MONITOR.increment("credit_releases_total", labels={"reason": reason, "operation": operation})


def record_credit_release_skipped(reason: str, operation: str = "unknown") -> None:
    MONITOR.increment("credit_release_skipped_total", labels={"reason": reason, "operation": operation})


def record_credit_inconsistency(reason: str, operation: str = "unknown") -> None:
    MONITOR.increment("credit_inconsistencies_total", labels={"reason": reason, "operation": operation})


def record_payment_webhook_attempt(provider: str) -> None:
    MONITOR.increment("payment_webhook_attempts_total", labels={"provider": provider})


def record_payment_webhook_success(provider: str) -> None:
    MONITOR.increment("payment_webhook_success_total", labels={"provider": provider})


def record_payment_webhook_failure(reason: str, provider: str) -> None:
    MONITOR.increment("payment_webhook_failures_total", labels={"reason": reason, "provider": provider})


def record_payment_webhook_duplicate(provider: str) -> None:
    MONITOR.increment("payment_webhook_duplicates_total", labels={"provider": provider})


def record_websocket_connection() -> None:
    MONITOR.increment("websocket_connections_total")


def record_websocket_auth_failure(reason: str) -> None:
    MONITOR.increment("websocket_auth_failures_total", labels={"reason": reason})


def record_websocket_error(reason: str = "unhandled") -> None:
    MONITOR.increment("websocket_errors_total", labels={"reason": reason})


def record_business_signup() -> None:
    MONITOR.increment("business_signups_total")


def record_backup_success(timestamp: Optional[float] = None) -> None:
    MONITOR.set_gauge("backup_last_success_timestamp", timestamp if timestamp is not None else time.time())
    MONITOR.increment("backup_verified_total")


def record_backup_failure(reason: str = "failed") -> None:
    MONITOR.increment("backup_failures_total", labels={"reason": reason})


def set_support_backlog(count: int) -> None:
    MONITOR.set_gauge("support_unresolved_issues", max(0, int(count)))
