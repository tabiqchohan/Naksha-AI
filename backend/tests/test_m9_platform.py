import uuid

import pytest
from starlette.websockets import WebSocketDisconnect

from app.auth.auth_utils import get_password_hash
from app.database import SessionLocal
from app.models.monetization_models import AdminAuditLog, CreditLedger
from app.models.schemas import Door, FloorPlan, Plot, Room, Window
from app.models.user_models import User
from app.routers.collaboration import manager
from app.services.cbm_adapter import CBMAdapter


def _valid_cbm_payload(project_id="m9_project", title="M9 Villa"):
    plan = FloorPlan(
        id=project_id,
        title=title,
        plot=Plot(width=25.0, length=45.0, unit="feet", marla_size=5.0, total_area_sqft=1125.0),
        rooms=[
            Room(
                id="m9_bedroom",
                name="Bedroom",
                type="bedroom",
                x=0,
                y=0,
                width=12,
                length=12,
                sqft=144.0,
                floor_level=0,
            )
        ],
        doors=[Door(id="m9_door", room_name="Bedroom", wall="north", position=3.0, width=3.0)],
        windows=[Window(id="m9_window", room_name="Bedroom", wall="east", position=3.0, width=3.0)],
    )
    return CBMAdapter.serialize(CBMAdapter.to_cbm(plan))


def _invalid_cbm_payload():
    return {
        "schema_version": "1.1.0",
        "project_id": "m9_invalid",
        "title": "Invalid",
        "site": {"plot_width": -1, "plot_length": 45.0, "unit": "feet"},
    }


def _save_project(client, headers, title="M9 House"):
    response = client.post(
        "/api/v1/projects/save",
        json={
            "title": title,
            "building_type": "house",
            "floors": 1,
            "plot_width": 25,
            "plot_length": 45,
            "prompt": "m9 test",
            "floor_plan_data": {"cbm": _valid_cbm_payload(title=title)},
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["project_id"], response.json()["revision"]


def _register_user(client, prefix="m9user"):
    username = f"{prefix}{uuid.uuid4().hex[:8]}"
    email = f"{username}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "pass12345"},
    )
    assert response.status_code == 200, response.text
    token = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": "pass12345"},
    ).json()["access_token"]
    return {
        "username": username,
        "email": email,
        "password": "pass12345",
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


def _user_id(username):
    db = SessionLocal()
    try:
        return db.query(User).filter(User.username == username).first().id
    finally:
        db.close()


def _admin_headers(client, user):
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == user["username"]).first()
        admin.is_admin = True
        admin.is_active = True
        db.commit()
        admin_id = admin.id
    finally:
        db.close()
    token = client.post(
        "/api/v1/auth/login",
        data={"username": user["username"], "password": user["password"]},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, admin_id


def test_m9_authentication_and_profile_security(client, user):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/api/v1/auth/me/credits/history").status_code == 401

    wrong = client.patch(
        "/api/v1/auth/me",
        json={"current_password": "wrongpass", "full_name": "Should Not Apply"},
        headers=user["headers"],
    )
    assert wrong.status_code == 403

    updated = client.patch(
        "/api/v1/auth/me",
        json={"current_password": user["password"], "full_name": "M9 Owner"},
        headers=user["headers"],
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "M9 Owner"

    history = client.get("/api/v1/auth/me/credits/history", headers=user["headers"])
    assert history.status_code == 200
    assert history.json()["user_id"] == _user_id(user["username"])
    assert history.json()["balance"] >= 0
    assert isinstance(history.json()["ledger"], list)
    assert isinstance(history.json()["usages"], list)


def test_m9_project_ownership_and_idor_protection(client, user):
    project_id, revision = _save_project(client, user["headers"])
    assert revision == 1
    other = _register_user(client, "m9other")

    assert client.get(f"/api/v1/projects/{project_id}", headers=other["headers"]).status_code == 404
    assert client.put(
        f"/api/v1/projects/{project_id}",
        json={"title": "Stolen", "expected_revision": 1},
        headers=other["headers"],
    ).status_code == 404
    assert client.delete(f"/api/v1/projects/{project_id}", headers=other["headers"]).status_code == 404
    assert client.get(f"/api/v1/projects/{project_id}/revisions", headers=other["headers"]).status_code == 404
    assert client.post(f"/api/v1/projects/{project_id}/duplicate", headers=other["headers"]).status_code == 404

    cbm = _valid_cbm_payload(project_id=project_id)
    assert client.post(
        "/api/v1/plans/cbm-export-project",
        json={"cbm": cbm, "project_id": project_id},
        headers=other["headers"],
    ).status_code in (400, 403)

    assert client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).status_code == 200


def test_m9_revision_conflict_history_restore_and_duplicate(client, user):
    project_id, revision = _save_project(client, user["headers"])
    assert revision == 1

    updated = client.put(
        f"/api/v1/projects/{project_id}",
        json={
            "title": "M9 House V2",
            "expected_revision": 1,
            "floor_plan_data": {"cbm": _valid_cbm_payload(project_id=project_id, title="V2")},
        },
        headers=user["headers"],
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["revision"] == 2

    stale = client.put(
        f"/api/v1/projects/{project_id}",
        json={
            "title": "Stale",
            "expected_revision": 1,
            "floor_plan_data": {"cbm": _valid_cbm_payload(project_id=project_id, title="Stale")},
        },
        headers=user["headers"],
    )
    assert stale.status_code == 409
    assert stale.json()["detail"]["current_revision"] == 2
    assert stale.json()["detail"]["expected_revision"] == 1

    failed = client.put(
        f"/api/v1/projects/{project_id}",
        json={
            "title": "Invalid",
            "expected_revision": 2,
            "floor_plan_data": {"cbm": _invalid_cbm_payload()},
        },
        headers=user["headers"],
    )
    assert failed.status_code == 400
    assert client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).json()["revision"] == 2

    history = client.get(f"/api/v1/projects/{project_id}/revisions", headers=user["headers"])
    assert history.status_code == 200
    records = history.json()["revisions"]
    assert [record["revision"] for record in records] == [1, 2]
    assert all(record["actor"]["id"] == _user_id(user["username"]) for record in records)
    assert all(record["timestamp"] for record in records)
    assert "revisions" not in records[0]

    first = client.get(f"/api/v1/projects/{project_id}/revisions/1", headers=user["headers"])
    assert first.status_code == 200
    assert first.json()["cbm"]["title"] == "M9 House"

    restored = client.post(
        f"/api/v1/projects/{project_id}/revisions/1/restore",
        json={"expected_revision": 2},
        headers=user["headers"],
    )
    assert restored.status_code == 200
    assert restored.json()["revision"] == 3
    current = client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).json()
    assert current["floor_plan_data"]["cbm"] == first.json()["cbm"]

    duplicate = client.post(f"/api/v1/projects/{project_id}/duplicate", headers=user["headers"])
    assert duplicate.status_code == 200
    assert duplicate.json()["revision"] == 1
    assert client.get(f"/api/v1/projects/{duplicate.json()['project_id']}", headers=user["headers"]).status_code == 200


def _denial_code(attempt):
    return getattr(attempt.value, "code", None)


def test_m9_websocket_authentication_and_cross_user_rejection(client, user):
    project_id, _ = _save_project(client, user["headers"])
    other = _register_user(client, "m9wsother")

    with pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect(f"/ws/projects/{project_id}"):
            pass
    assert _denial_code(denied) == 4401

    with pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect(
            f"/ws/projects/{project_id}",
            headers={"Authorization": "Bearer invalid"},
        ):
            pass
    assert _denial_code(denied) == 4401

    with pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect(f"/ws/projects/{project_id}", headers=other["headers"]):
            pass
    assert _denial_code(denied) == 4403


def test_m9_websocket_revision_aware_updates_and_cleanup(client, user):
    project_id, revision = _save_project(client, user["headers"])
    user_pk = _user_id(user["username"])

    with client.websocket_connect(f"/ws/projects/{project_id}", headers=user["headers"]) as socket:
        socket.send_json({"type": "ping"})
        assert socket.receive_json()["type"] == "pong"

        socket.send_json({"type": "cbm_update", "expected_revision": revision})
        missing_cbm = socket.receive_json()
        assert missing_cbm["code"] == "INVALID_CBM"

        socket.send_json(
            {
                "type": "cbm_update",
                "expected_revision": revision,
                "cbm": _invalid_cbm_payload(),
            }
        )
        invalid_cbm = socket.receive_json()
        assert invalid_cbm["code"] == "UPDATE_REJECTED"
        assert client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).json()["revision"] == revision

        socket.send_json(
            {
                "type": "cbm_update",
                "expected_revision": 999,
                "cbm": _valid_cbm_payload(project_id=project_id, title="Conflict"),
            }
        )
        conflict = socket.receive_json()
        assert conflict["code"] == "REVISION_CONFLICT"
        assert conflict["current_revision"] == revision
        assert client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).json()["revision"] == revision

        socket.send_json(
            {
                "type": "cbm_update",
                "expected_revision": revision,
                "cbm": _valid_cbm_payload(project_id=project_id, title="WebSocket V2"),
                "request_id": "m9_ws_update_1",
            }
        )
        saved = socket.receive_json()
        assert saved["type"] == "cbm_update"
        assert saved["revision"] == revision + 1

    assert all(connection.user_id != user_pk for connections in manager.active_connections.values() for connection in connections)

    with client.websocket_connect(f"/ws/projects/{project_id}", headers=user["headers"]) as socket:
        socket.send_json(
            {
                "type": "cbm_update",
                "expected_revision": revision,
                "cbm": _valid_cbm_payload(project_id=project_id, title="Reconnect Stale"),
            }
        )
        reconnect_conflict = socket.receive_json()
        assert reconnect_conflict["code"] == "REVISION_CONFLICT"
        assert reconnect_conflict["current_revision"] == revision + 1
        assert client.get(f"/api/v1/projects/{project_id}", headers=user["headers"]).json()["revision"] == revision + 1


def test_m9_admin_audit_and_credit_adjustment(client, user):
    project_id, _ = _save_project(client, user["headers"])
    assert client.get("/api/v1/admin/audit-logs", headers=user["headers"]).status_code == 403
    assert client.post(
        f"/api/v1/admin/users/{_user_id(user['username'])}/access",
        json={"is_active": True, "reason": "unauthorized", "reference_id": "m9_bad_access"},
        headers=user["headers"],
    ).status_code == 403

    admin_headers, admin_id = _admin_headers(client, _register_user(client, "m9admin"))
    target_id = _user_id(user["username"])
    access_ref = f"m9_access_{uuid.uuid4().hex[:8]}"
    access = client.post(
        f"/api/v1/admin/users/{target_id}/access",
        json={"is_active": True, "reason": "M9 access audit test", "reference_id": access_ref},
        headers=admin_headers,
    )
    assert access.status_code == 200, access.text
    duplicate_access = client.post(
        f"/api/v1/admin/users/{target_id}/access",
        json={"is_active": True, "reason": "M9 access audit duplicate", "reference_id": access_ref},
        headers=admin_headers,
    )
    assert duplicate_access.status_code == 409

    moderate_ref = f"m9_project_{uuid.uuid4().hex[:8]}"
    moderate = client.post(
        f"/api/v1/admin/projects/{project_id}/moderate",
        json={"flagged": True, "reason": "M9 moderation audit test", "reference_id": moderate_ref},
        headers=admin_headers,
    )
    assert moderate.status_code == 200, moderate.text
    assert moderate.json()["flagged"] is True

    adjustment_ref = f"m9_credit_{uuid.uuid4().hex[:8]}"
    adjusted = client.post(
        f"/api/v1/admin/users/{target_id}/adjust-credits",
        json={"amount": 5, "reason": "M9 audited credit grant", "reference_id": adjustment_ref},
        headers=admin_headers,
    )
    assert adjusted.status_code == 200, adjusted.text
    repeated = client.post(
        f"/api/v1/admin/users/{target_id}/adjust-credits",
        json={"amount": 5, "reason": "M9 duplicate credit grant", "reference_id": adjustment_ref},
        headers=admin_headers,
    )
    assert repeated.status_code == 400

    history = client.get("/api/v1/auth/me/credits/history", headers=user["headers"]).json()
    ledger = [entry for entry in history["ledger"] if entry["idempotency_ref"] == f"admin_adj_{adjustment_ref}"]
    assert len(ledger) == 1
    assert ledger[0]["amount"] == 5
    assert ledger[0]["description"].startswith(f"Admin adjustment by admin #{admin_id}")

    audit = client.get("/api/v1/admin/audit-logs", headers=admin_headers).json()["audit_logs"]
    actions = {entry["action_type"] for entry in audit}
    assert "UPDATE_ACCOUNT_ACCESS" in actions
    assert "MODERATE_PROJECT" in actions
    assert "ADMIN_CREDIT_ADJUSTMENT" in actions
    m9_reasons = {
        "M9 access audit test",
        "M9 moderation audit test",
        "M9 audited credit grant",
    }
    m9_logs = [entry for entry in audit if entry["reason"] in m9_reasons]
    assert len(m9_logs) == 3
    assert all(entry["admin_user_id"] == admin_id for entry in m9_logs)

    db = SessionLocal()
    try:
        assert db.query(AdminAuditLog).filter_by(request_id=f"aud_access_{access_ref}").count() == 1
        assert db.query(AdminAuditLog).filter_by(request_id=f"aud_project_{moderate_ref}").count() == 1
        assert db.query(CreditLedger).filter_by(idempotency_ref=f"admin_adj_{adjustment_ref}").count() == 1
    finally:
        db.close()
