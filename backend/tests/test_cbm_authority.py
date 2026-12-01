import pytest

from app.models.cbm_schemas import CBM_SCHEMA_VERSION, CanonicalBuildingModel
from app.models.schemas import Door, FloorPlan, FurnitureItem, Plot, Room, Window
from app.services.cbm_adapter import CBMAdapter


def _legacy_plan(plan_id="authority_plan"):
    return FloorPlan(
        id=plan_id,
        title="Authority Test Plan",
        description="M1 canonical authority fixture",
        plot=Plot(width=25.0, length=45.0, unit="feet", marla_size=5.0, total_area_sqft=1125.0),
        rooms=[
            Room(
                id="room_living",
                name="Drawing Room",
                type="drawing_room",
                x=0,
                y=0,
                width=25,
                length=20,
                sqft=500.0,
                floor_level=0,
                furniture=[FurnitureItem(id="f1", type="sofa", x=1, y=1, width=6, length=3)],
            ),
            Room(
                id="room_kitchen",
                name="Kitchenette",
                type="kitchen",
                x=0,
                y=20,
                width=12,
                length=10,
                sqft=120.0,
                floor_level=0,
            ),
        ],
        doors=[Door(id="door_1", room_name="Kitchenette", wall="north", position=2.0, width=3.0)],
        windows=[Window(id="window_1", room_name="Drawing Room", wall="west", position=4.0, width=4.0)],
        warnings=["legacy warning"],
        bylaws_report={"pack_id": "pakistan_generic", "passed": True},
        vastu_report={"score": 88},
        impact_summary={"summary": "ok"},
        version=7,
        disclaimer="legacy disclaimer",
    )


def _valid_cbm():
    return CBMAdapter.to_cbm(_legacy_plan())


def test_schema_construction_and_deterministic_serialization():
    cbm = _valid_cbm()
    assert cbm.schema_version == CBM_SCHEMA_VERSION
    assert cbm.site.site_id
    assert cbm.levels and cbm.walls and cbm.rooms and cbm.slabs and cbm.ceilings
    assert cbm.roof is not None
    assert cbm.materials
    assert CBMAdapter.serialize(cbm) == CBMAdapter.serialize(cbm)


def test_duplicate_identifiers_rejected():
    cbm = CBMAdapter.deserialize(CBMAdapter.serialize(_valid_cbm()))
    cbm.walls[1].id = cbm.walls[0].id
    errors = CBMAdapter.validate_cbm(cbm)
    assert any("Duplicate wall identifier" in error for error in errors)


def test_invalid_level_ownership_rejected():
    cbm = CBMAdapter.deserialize(CBMAdapter.serialize(_valid_cbm()))
    cbm.rooms[0].level_id = "lvl_missing"
    cbm.walls[0].level_id = "lvl_missing"
    errors = CBMAdapter.validate_cbm(cbm)
    assert any("Room" in error and "lvl_missing" in error for error in errors)
    assert any("Wall" in error and "lvl_missing" in error for error in errors)


def test_invalid_opening_host_rejected():
    cbm = CBMAdapter.deserialize(CBMAdapter.serialize(_valid_cbm()))
    cbm.openings[0].wall_id = "wall_missing"
    errors = CBMAdapter.validate_cbm(cbm)
    assert any("non-existent wall ID 'wall_missing'" in error for error in errors)


def test_invalid_polygon_geometry_rejected():
    cbm = CBMAdapter.deserialize(CBMAdapter.serialize(_valid_cbm()))
    cbm.rooms[0].polygon = [(0, 0), (10, 10), (0, 10), (10, 0)]
    errors = CBMAdapter.validate_cbm(cbm)
    assert any("invalid geometry" in error for error in errors)


def test_opening_must_fit_host_wall():
    cbm = CBMAdapter.deserialize(CBMAdapter.serialize(_valid_cbm()))
    wall = cbm.walls[0]
    cbm.openings = [
        CanonicalBuildingModel.model_validate(CBMAdapter.serialize(cbm)).openings[0].model_copy(
            update={"wall_id": wall.id, "level_id": wall.level_id, "offset_from_start": 24.0, "width": 4.0}
        )
    ]
    errors = CBMAdapter.validate_cbm(cbm)
    assert any("exceeds host wall" in error for error in errors)


def test_legacy_to_cbm_to_legacy_preserves_supported_data():
    plan = _legacy_plan()
    cbm = CBMAdapter.to_cbm(plan)
    restored = CBMAdapter.from_cbm(cbm)

    assert restored.id == plan.id
    assert restored.title == plan.title
    assert restored.plot.width == plan.plot.width
    assert restored.plot.length == plan.plot.length
    assert [(room.id, room.name, room.type, room.x, room.y, room.width, room.length, room.floor_level) for room in restored.rooms] == [
        (room.id, room.name, room.type, room.x, room.y, room.width, room.length, room.floor_level)
        for room in plan.rooms
    ]
    assert restored.rooms[0].furniture == plan.rooms[0].furniture
    assert [(door.id, door.room_name, door.wall, door.position, door.width) for door in restored.doors] == [
        (door.id, door.room_name, door.wall, door.position, door.width) for door in plan.doors
    ]
    assert [(window.id, window.room_name, window.wall, window.position, window.width) for window in restored.windows] == [
        (window.id, window.room_name, window.wall, window.position, window.width) for window in plan.windows
    ]
    assert restored.bylaws_report == plan.bylaws_report
    assert restored.vastu_report == plan.vastu_report
    assert restored.impact_summary == plan.impact_summary
    assert restored.version == plan.version
    assert restored.disclaimer == plan.disclaimer
    assert "legacy warning" in restored.warnings


def test_stable_ids_survive_serialization_and_conversion():
    cbm = CBMAdapter.to_cbm(_legacy_plan())
    serialized = CBMAdapter.serialize(cbm)
    reconstructed = CBMAdapter.deserialize(serialized)
    assert [wall.id for wall in reconstructed.walls] == [wall.id for wall in cbm.walls]
    assert [room.id for room in reconstructed.rooms] == [room.id for room in cbm.rooms]

    legacy_copy = CBMAdapter.from_cbm(reconstructed)
    regenerated = CBMAdapter.to_cbm(legacy_copy)
    assert [wall.id for wall in regenerated.walls] == [wall.id for wall in cbm.walls]
    assert [room.id for room in regenerated.rooms] == [room.id for room in cbm.rooms]


def test_no_hardcoded_room_wall_or_level_mapping():
    plan = FloorPlan(
        id="unique_room_plan",
        title="Unique Room",
        plot=Plot(width=20.0, length=30.0),
        rooms=[Room(id="archive", name="Archive Store", type="store", x=0, y=0, width=10, length=10)],
        doors=[Door(id="unique_door", room_name="Archive Store", wall="west", position=3.0, width=3.0)],
        windows=[Window(id="unique_window", room_name="Archive Store", wall="north", position=2.0, width=3.0)],
    )
    cbm = CBMAdapter.to_cbm(plan)
    restored = CBMAdapter.from_cbm(cbm)
    assert restored.doors[0].room_name == "Archive Store"
    assert restored.doors[0].wall == "west"
    assert restored.windows[0].room_name == "Archive Store"
    assert restored.windows[0].wall == "north"
    assert not any("Living Room" in str(opening.metadata) for opening in cbm.openings)


def test_unmapped_legacy_opening_is_reported():
    plan = FloorPlan(
        id="unmapped_plan",
        title="Unmapped",
        plot=Plot(width=20.0, length=30.0),
        rooms=[Room(id="r1", name="Room One", type="store", x=0, y=0, width=10, length=10)],
        doors=[Door(id="ghost_door", room_name="Missing Room", wall="north", position=1.0)],
    )
    cbm = CBMAdapter.to_cbm(plan)
    assert all(opening.id != "ghost_door" for opening in cbm.openings)
    assert any("ghost_door" in warning and "could not be mapped" in warning for warning in cbm.metadata["warnings"])


def test_shared_walls_are_deduplicated_with_stable_identity():
    plan = FloorPlan(
        id="shared_wall_plan",
        title="Shared Wall",
        plot=Plot(width=30.0, length=20.0),
        rooms=[
            Room(id="r1", name="Room One", type="bedroom", x=0, y=0, width=20, length=20),
            Room(id="r2", name="Room Two", type="bedroom", x=20, y=0, width=10, length=20),
        ],
    )
    cbm = CBMAdapter.to_cbm(plan)
    shared = [
        wall
        for wall in cbm.walls
        if {wall.start, wall.end} == {(20.0, 0.0), (20.0, 20.0)}
    ]
    assert len(shared) == 1
    wall = shared[0]
    assert wall.owner_room_id == "r1"
    assert wall.shared_with_room_ids == ["r2"]
    assert wall.shared_wall_id == wall.id
    assert wall.is_shared is True
    assert CBMAdapter.validate_cbm(cbm) == []


def test_versioning_supports_current_legacy_and_rejects_future_versions():
    cbm = _valid_cbm()
    cbm.schema_version = "1.0.0"
    cbm.metadata["compatibility_marker"] = {"source": "legacy"}
    restored = CBMAdapter.deserialize(CBMAdapter.serialize(cbm))
    assert restored.schema_version == "1.0.0"
    assert restored.metadata["compatibility_marker"] == {"source": "legacy"}
    assert [wall.id for wall in restored.walls] == [wall.id for wall in cbm.walls]

    payload = CBMAdapter.serialize(_valid_cbm())
    payload["schema_version"] = "2.0.0"
    with pytest.raises(ValueError, match="Unsupported CBM schema version"):
        CBMAdapter.deserialize(payload)


def test_api_accepts_valid_cbm_and_returns_canonical_serialization(client, user):
    cbm = _valid_cbm()
    payload = CBMAdapter.serialize(cbm)
    response = client.post("/api/v1/plans/cbm-update", json=payload, headers=user["headers"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "success"
    assert body["cbm"]["schema_version"] == CBM_SCHEMA_VERSION
    assert body["cbm"]["walls"][0]["id"] == cbm.walls[0].id if cbm.walls else True
    assert "floor_plan" in body


def test_api_rejects_invalid_cbm(client, user):
    payload = CBMAdapter.serialize(_valid_cbm())
    payload["openings"][0]["wall_id"] = "missing_wall"
    response = client.post("/api/v1/plans/cbm-update", json=payload, headers=user["headers"])
    assert response.status_code == 400, response.text
    assert "missing_wall" in response.text
