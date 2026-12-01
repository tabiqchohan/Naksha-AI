import hashlib
import hmac
import json


def _sign_payload(secret: str, payload: bytes) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def test_dev_purchase_grant_is_recorded_in_ledger(client, user):
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    purchase = client.post(
        "/api/v1/payments/purchase",
        json={"credits": 10, "payment_method": "dev"},
        headers=user["headers"],
    )
    txn = purchase.json()["transaction_id"]
    client.post(f"/api/v1/payments/verify/{txn}", headers=user["headers"])

    after = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after == before + 10

    history = client.get("/api/v1/auth/me/credits/history", headers=user["headers"]).json()
    purchase_entries = [
        entry for entry in history["ledger"]
        if entry["entry_type"] == "purchase" and entry["idempotency_ref"] == f"txn_{txn}"
    ]
    assert len(purchase_entries) == 1


def test_duplicate_jazzcash_webhook_grants_credits_once(client, user, monkeypatch):
    secret = "m10-jazzcash-secret"
    monkeypatch.setenv("JAZZCASH_HASH_KEY", secret)
    purchase = client.post(
        "/api/v1/payments/purchase",
        json={"credits": 25, "payment_method": "jazzcash"},
        headers=user["headers"],
    )
    txn = purchase.json()["transaction_id"]
    payload = json.dumps({
        "pp_TxnRefNo": txn,
        "pp_ResponseCode": "000",
        "pp_Amount": "100000",
    }).encode()
    headers = {"x-jazzcash-signature": _sign_payload(secret, payload)}

    first = client.post("/api/v1/payments/webhook/jazzcash", content=payload, headers=headers)
    assert first.status_code == 200
    assert first.json()["processed"] is True
    after_first = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]

    second = client.post("/api/v1/payments/webhook/jazzcash", content=payload, headers=headers)
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    after_second = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after_second == after_first


def test_jazzcash_invalid_amount_is_rejected_and_transaction_fails(client, user, monkeypatch):
    secret = "m10-jazzcash-secret"
    monkeypatch.setenv("JAZZCASH_HASH_KEY", secret)
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    purchase = client.post(
        "/api/v1/payments/purchase",
        json={"credits": 10, "payment_method": "jazzcash"},
        headers=user["headers"],
    )
    txn = purchase.json()["transaction_id"]
    payload = json.dumps({
        "pp_TxnRefNo": txn,
        "pp_ResponseCode": "000",
        "pp_Amount": "1",
    }).encode()
    headers = {"x-jazzcash-signature": _sign_payload(secret, payload)}

    response = client.post("/api/v1/payments/webhook/jazzcash", content=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["processed"] is False
    assert client.get(f"/api/v1/payments/transaction/{txn}", headers=user["headers"]).json()["status"] == "failed"
    assert client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"] == before


def test_local_webhooks_fail_closed_without_secret(client, monkeypatch):
    monkeypatch.delenv("JAZZCASH_HASH_KEY", raising=False)
    monkeypatch.delenv("EASYPAISA_HASH_KEY", raising=False)

    jazzcash = client.post("/api/v1/payments/webhook/jazzcash", content=b"{}")
    easypaisa = client.post("/api/v1/payments/webhook/easypaisa", content=b"{}")

    assert jazzcash.status_code == 503
    assert easypaisa.status_code == 503


def test_stripe_invalid_signature_returns_unauthorized(client, monkeypatch):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_123")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_m10_test")

    response = client.post(
        "/api/v1/payments/webhook/stripe",
        content=b'{"id":"evt_invalid_signature"}',
        headers={"stripe-signature": "t=1,v1=bad"},
    )

    assert response.status_code == 401


def test_stripe_valid_webhook_grants_once_and_is_idempotent(client, user, monkeypatch):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_xxx")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_m10_test")
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]

    purchase = client.post(
        "/api/v1/payments/purchase",
        json={"credits": 10, "payment_method": "stripe"},
        headers=user["headers"],
    )
    txn = purchase.json()["transaction_id"]

    event = {
        "id": "evt_m10_purchase_once",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "payment_status": "paid",
                "currency": "usd",
                "amount_total": 180,
                "metadata": {"transaction_id": txn},
            }
        },
    }
    monkeypatch.setattr("stripe.Webhook.construct_event", lambda payload, sig, secret: event)

    first = client.post(
        "/api/v1/payments/webhook/stripe",
        content=b"{}",
        headers={"stripe-signature": "valid"},
    )
    assert first.status_code == 200
    assert first.json()["processed"] is True
    after_first = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]
    assert after_first == before + 10

    second = client.post(
        "/api/v1/payments/webhook/stripe",
        content=b"{}",
        headers={"stripe-signature": "valid"},
    )
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"] == after_first


def test_stripe_invalid_amount_does_not_grant_credits(client, user, monkeypatch):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_xxx")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_m10_test")
    before = client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"]

    purchase = client.post(
        "/api/v1/payments/purchase",
        json={"credits": 10, "payment_method": "stripe"},
        headers=user["headers"],
    )
    txn = purchase.json()["transaction_id"]

    event = {
        "id": "evt_m10_invalid_amount",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "payment_status": "paid",
                "currency": "usd",
                "amount_total": 1,
                "metadata": {"transaction_id": txn},
            }
        },
    }
    monkeypatch.setattr("stripe.Webhook.construct_event", lambda payload, sig, secret: event)

    response = client.post(
        "/api/v1/payments/webhook/stripe",
        content=b"{}",
        headers={"stripe-signature": "valid"},
    )
    assert response.status_code == 200
    assert client.get(f"/api/v1/payments/transaction/{txn}", headers=user["headers"]).json()["status"] == "failed"
    assert client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"] == before
