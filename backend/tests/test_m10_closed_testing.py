import json
import threading
import uuid

import pytest

from app.database import SessionLocal
from app.models.monetization_models import CreditLedger, CreditUsage
from app.models.user_models import User
from app.services.credit_service import CreditService


def _register(client, monkeypatch, subscriptions_enabled=False):
    from app.config import settings
    monkeypatch.setattr(settings, "SUBSCRIPTIONS_ENABLED", subscriptions_enabled)
    username = f"m10{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"
    password = "pass12345"
    reg = client.post("/api/v1/auth/register", json={"email": email, "username": username, "password": password})
    assert reg.status_code == 200, reg.text
    token = client.post("/api/v1/auth/login", data={"username": username, "password": password}).json()["access_token"]
    return {"username": username, "email": email, "password": password, "headers": {"Authorization": f"Bearer {token}"}}


def test_one_time_24_credit_allocation_is_idempotent(client, monkeypatch):
    user = _register(client, monkeypatch, subscriptions_enabled=False)
    me = client.get("/api/v1/auth/me", headers=user["headers"]).json()
    assert me["credits"] == 24

    # Repeated login, /me, and direct service calls should not grant again
    client.post("/api/v1/auth/login", data={"username": user["username"], "password": user["password"]})
    client.get("/api/v1/auth/me", headers=user["headers"])
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.email == user["email"]).first()
        CreditService.ensure_closed_testing_allocation(db_user, db)
        CreditService.ensure_closed_testing_allocation(db_user, db)
        db.refresh(db_user)
        assert db_user.credits == 24
        refs = [e.idempotency_ref for e in db.query(CreditLedger).filter(CreditLedger.user_id == db_user.id).all()]
        assert refs.count(f"closed_testing_alloc_v1_{db_user.id}") == 1
    finally:
        db.close()


def test_closed_testing_allocation_preserves_existing_balances(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "SUBSCRIPTIONS_ENABLED", True)
    username = f"legacy{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"
    password = "pass12345"
    reg = client.post("/api/v1/auth/register", json={"email": email, "username": username, "password": password})
    assert reg.status_code == 200
    token = client.post("/api/v1/auth/login", data={"username": username, "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create existing legitimate balance/history while subscriptions enabled.
    purchase = client.post("/api/v1/payments/purchase", json={"credits": 10, "payment_method": "dev"}, headers=headers)
    txn = purchase.json()["transaction_id"]
    verify = client.post(f"/api/v1/payments/verify/{txn}", headers=headers)
    assert verify.status_code == 200
    before = client.get("/api/v1/auth/me", headers=headers).json()["credits"]
    assert before >= 34

    monkeypatch.setattr(settings, "SUBSCRIPTIONS_ENABLED", False)
    after = client.get("/api/v1/auth/me", headers=headers).json()["credits"]
    assert after == before

    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.email == email).first()
        marker = db.query(CreditLedger).filter_by(idempotency_ref=f"closed_testing_alloc_v1_{db_user.id}").first()
        assert marker is not None
        assert marker.amount == 0
    finally:
        db.close()


def test_generation_reserves_8_commits_once_and_blocks_fourth(client, user, plan_factory):
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    for i in range(3):
        res = plan_factory(user["headers"], idempotency_key=f"m10-gen-{i}")
        assert res.status_code == 200, res.text
    after = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after == before - 24

    blocked = plan_factory(user["headers"], idempotency_key="m10-gen-blocked")
    assert blocked.status_code == 403

    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.username == user["username"]).first()
        usages = db.query(CreditUsage).filter(CreditUsage.user_id == db_user.id, CreditUsage.operation_type == "plan_generation").all()
        assert len([u for u in usages if u.status == "completed"]) == 3
        assert all(u.credit_cost == 8 for u in usages)
    finally:
        db.close()


def test_failed_generation_refunds_full_reservation(client, user, monkeypatch):
    from app.services import ai_engine as ai_engine_module

    async def boom(_request):
        raise RuntimeError("forced failure")

    monkeypatch.setattr(ai_engine_module.AIEngine, "generate_floor_plan", boom)
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    res = client.post("/api/v1/plans/generate", json={
        "prompt": "fail case", "plot_width": 25, "plot_length": 45, "building_type": "house", "floors": 1,
        "bedrooms": 3, "bathrooms": 2, "bylaws_pack": "pakistan_generic", "rate_per_sqft_pkr": 3456,
        "idempotency_key": "m10-fail-refund"
    }, headers=user["headers"])
    assert res.status_code == 500
    after = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after == before

    db = SessionLocal()
    try:
        usage = db.query(CreditUsage).filter_by(idempotency_key="m10-fail-refund").first()
        assert usage is not None
        assert usage.status == "released"
        refund = db.query(CreditLedger).filter_by(idempotency_ref="rel_m10-fail-refund").first()
        assert refund is not None
        assert refund.amount == 8
    finally:
        db.close()


def test_duplicate_generation_request_does_not_double_charge(client, user, plan_factory):
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    first = plan_factory(user["headers"], idempotency_key="dup-gen-1")
    assert first.status_code == 200
    second = plan_factory(user["headers"], idempotency_key="dup-gen-1")
    assert second.status_code == 409
    after = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after == before - 8


def test_variant_generation_uses_same_reservation_rules(client, user):
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    payload = {"base": {
        "prompt": "3 marla house", "plot_width": 20, "plot_length": 35, "building_type": "house", "floors": 1,
        "bedrooms": 2, "bathrooms": 2
    }, "count": 3, "idempotency_key": "m10-var-1"}
    res = client.post("/api/v1/plans/generate-variants", json=payload, headers=user["headers"])
    assert res.status_code == 200, res.text
    dup = client.post("/api/v1/plans/generate-variants", json=payload, headers=user["headers"])
    assert dup.status_code == 409
    after = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after == before - 8


def test_concurrent_generation_requests_cannot_overspend(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "SUBSCRIPTIONS_ENABLED", False)
    username = f"race{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"
    reg = client.post("/api/v1/auth/register", json={"email": email, "username": username, "password": "pass12345"})
    assert reg.status_code == 200
    token = client.post("/api/v1/auth/login", data={"username": username, "password": "pass12345"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # reduce to exactly 8 credits for deterministic race
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.email == email).first()
        db_user.credits = 8
        db.commit()
    finally:
        db.close()

    payload1 = {"prompt": "race1", "plot_width": 25, "plot_length": 45, "building_type": "house", "floors": 1, "bedrooms": 3, "bathrooms": 2, "idempotency_key": "race-1"}
    payload2 = {"prompt": "race2", "plot_width": 25, "plot_length": 45, "building_type": "house", "floors": 1, "bedrooms": 3, "bathrooms": 2, "idempotency_key": "race-2"}
    results = {}

    def call(name, payload):
        results[name] = client.post("/api/v1/plans/generate", json=payload, headers=headers)

    t1 = threading.Thread(target=call, args=("a", payload1))
    t2 = threading.Thread(target=call, args=("b", payload2))
    t1.start(); t2.start(); t1.join(); t2.join()

    codes = sorted([results["a"].status_code, results["b"].status_code])
    assert codes in ([200, 403], [403, 403], [200, 500]) or codes[0] in (200, 403)
    # Key invariant: balance never negative and not more than one successful 8-credit charge
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.email == email).first()
        assert db_user.credits >= 0
        completed = db.query(CreditUsage).filter(CreditUsage.user_id == db_user.id, CreditUsage.status == "completed").count()
        assert completed <= 1
        reservations = db.query(CreditLedger).filter(CreditLedger.user_id == db_user.id, CreditLedger.entry_type == "reservation").count()
        assert reservations <= 1
    finally:
        db.close()


def test_flag_off_blocks_paid_checkout_and_purchases(client, user, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "SUBSCRIPTIONS_ENABLED", False)
    assert client.post("/api/v1/payments/purchase", json={"credits": 10, "payment_method": "dev"}, headers=user["headers"]).status_code == 403
    assert client.post("/api/v1/payments/subscription/checkout", json={"plan_slug": "pro"}, headers=user["headers"]).status_code == 403
    assert client.post("/api/v1/payments/subscription/local-checkout", json={"plan_slug": "pro", "payment_method": "jazzcash"}, headers=user["headers"]).status_code == 403
    assert client.post("/api/v1/payments/subscription/local-renew", headers=user["headers"]).status_code == 403


def test_pricing_catalog_consistency(client):
    pricing = client.get("/api/v1/payments/pricing").json()
    catalog = pricing["plan_catalog"]
    assert catalog["free"] == {"usd": 0, "pkr": 0, "credits": 10, "name": "Free"}
    assert catalog["starter"]["pkr"] == 1499 and catalog["starter"]["usd"] == 7 and catalog["starter"]["credits"] == 80
    assert catalog["pro"]["pkr"] == 4499 and catalog["pro"]["usd"] == 19 and catalog["pro"]["credits"] == 300
    assert catalog["architect"]["pkr"] == 11999 and catalog["architect"]["usd"] == 49 and catalog["architect"]["credits"] == 1000
    assert catalog["studio"]["pkr"] == 29999 and catalog["studio"]["usd"] == 129 and catalog["studio"]["credits"] == 3000
    assert pricing["closed_testing"]["initial_allocation_credits"] == 24
    assert pricing["closed_testing"]["generation_cost_credits"] == 8
