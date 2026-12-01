import pytest

from app.models.schemas import Door, FloorPlan, Plot, Room, Window
from app.services.cbm_adapter import CBMAdapter


def _legacy_plan(plan_id="m4_editor_validation"):
    return FloorPlan(
        id=plan_id,
        title="M4 Editor Validation Plan",
        plot=Plot(width=25.0, length=45.0, unit="feet", marla_size=5.0, total_area_sqft=1125.0),
        rooms=[
            Room(
                id="room_living",
                name="Living Room",
                type="living_room",
                x=3.0,
                y=6.0,
                width=19.0,
                length=16.0,
                sqft=304.0,
                floor_level=0,
            ),
            Room(
                id="room_kitchen",
                name="Kitchen",
                type="kitchen",
                x=3.0,
                y=22.0,
                width=10.0,
                length=12.0,
                sqft=120.0,
                floor_level=0,
            ),
        ],
        doors=[Door(id="door_1", room_name="Kitchen", wall="north", position=2.0, width=3.0)],
        windows=[Window(id="window_1", room_name="Living Room", wall="west", position=4.0, width=4.0)],
    )


def _valid_cbm_payload(plan_id="m4_editor_validation"):
    cbm = CBMAdapter.to_cbm(_legacy_plan(plan_id))
    cbm.site.setbacks = {"front": 0.0, "rear": 0.0, "left": 0.0, "right": 0.0}
    return CBMAdapter.serialize(cbm)


def _post_validate(client, headers, payload):
    return client.post("/api/v1/plans/cbm-validate", json={"cbm": payload}, headers=headers)


def test_editor_validation_endpoint_accepts_valid_cbm(client, user):
    response = _post_validate(client, user["headers"], _valid_cbm_payload())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "success"
    assert body["is_valid"] is True
    assert body["errors"] == []
    assert body["cbm"]["schema_version"] == "1.1.0"
    assert body["details"]["validated_rooms"] == 2


def test_editor_validation_endpoint_rejects_invalid_polygon(client, user):
    payload = _valid_cbm_payload()
    payload["rooms"][0]["polygon"] = [[3.0, 6.0], [22.0, 6.0], [3.0, 22.0], [22.0, 22.0]]
    response = _post_validate(client, user["headers"], payload)
    assert response.status_code == 400, response.text
    detail = response.json()["detail"]
    assert "Invalid CBM payload" in detail or "invalid geometry" in detail.lower()


def test_editor_validation_endpoint_rejects_opening_outside_host_wall(client, user):
    payload = _valid_cbm_payload()
    payload["openings"][0]["offset_from_start"] = 999.0
    response = _post_validate(client, user["headers"], payload)
    assert response.status_code == 400, response.text
    assert "exceeds host wall" in response.json()["detail"]


def test_editor_validation_endpoint_rejects_invalid_level_ownership(client, user):
    payload = _valid_cbm_payload()
    payload["rooms"][0]["level_id"] = "lvl_missing"
    response = _post_validate(client, user["headers"], payload)
    assert response.status_code == 400, response.text
    assert "lvl_missing" in response.json()["detail"]


def test_editor_validation_endpoint_rejects_unsupported_schema_version(client, user):
    payload = _valid_cbm_payload()
    payload["schema_version"] = "9.9.9"
    response = _post_validate(client, user["headers"], payload)
    assert response.status_code == 400, response.text
    assert "Unsupported CBM schema version" in response.json()["detail"]
