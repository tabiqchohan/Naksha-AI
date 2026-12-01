import pytest

from app.models.cbm_schemas import (
    CBM_SCHEMA_VERSION,
    BuildingLevel,
    CanonicalBuildingModel,
    Opening,
    RoofStructure,
    RoomPolygon,
    SiteGeometry,
    StairFlight,
    WallSegment,
)
from app.services.cbm_3d_generator import CBM3DGenerator
from app.services.cbm_adapter import CBMAdapter


def build_model():
    site = SiteGeometry(plot_width=30.0, plot_length=45.0, unit="feet", marla_size=7.5, total_area_sqft=1350.0)
    level0 = BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=11.0)
    level1 = BuildingLevel(level_id="lvl_1", index=1, name="First Floor", elevation=11.0, height=11.0)
    walls = [
        WallSegment(id="wall_front", level_id="lvl_0", start=(0, 0), end=(30, 0), wall_type="exterior", height=11.0),
        WallSegment(id="wall_front_dup", level_id="lvl_0", start=(0, 0), end=(30, 0), wall_type="interior", height=11.0),
        WallSegment(id="wall_back", level_id="lvl_0", start=(0, 45), end=(30, 45), wall_type="exterior", height=11.0),
    ]
    rooms = [
        RoomPolygon(
            id="room_living",
            level_id="lvl_0",
            name="Living Room",
            room_type="living_room",
            polygon=[(0, 30), (30, 30), (30, 45), (0, 45)],
            area_sqft=450.0,
        )
    ]
    openings = [
        Opening(id="door_main", wall_id="wall_front", level_id="lvl_0", opening_type="door", offset_from_start=5.0, width=3.5, height=7.0),
        Opening(id="window_main", wall_id="wall_back", level_id="lvl_0", opening_type="window", offset_from_start=8.0, width=4.0, height=4.0, sill_height=3.0),
    ]
    stairs = [
        StairFlight(
            id="stair_main",
            level_id="lvl_0",
            target_level_id="lvl_1",
            start_point=(2, 10),
            end_point=(22, 10),
            width=5.0,
            riser_count=20,
            rise=11.0,
            run=20.0,
        )
    ]
    roof = RoofStructure(
        id="roof_main",
        roof_type="flat_parapet",
        overhang=1.0,
        elevation=22.0,
        polygon=[(0, 0), (30, 0), (30, 45), (0, 45)],
    )
    return CanonicalBuildingModel(
        schema_version=CBM_SCHEMA_VERSION,
        project_id="m5_scene_backend",
        title="M5 Backend Scene",
        site=site,
        levels=[level0, level1],
        walls=walls,
        rooms=rooms,
        openings=openings,
        stairs=stairs,
        roof=roof,
    )


def test_backend_scene_preserves_canonical_entities():
    payload = CBM3DGenerator.generate_3d_scene_payload(build_model())
    assert payload["schema"] == "nakshai.scene.v1"
    assert payload["counts"]["rooms"] == 1
    assert payload["counts"]["openings"] == 2
    assert payload["counts"]["stairs"] == 1
    assert payload["counts"]["walls"] == 2
    assert payload["counts"]["source_walls"] == 3
    assert payload["validation"]["valid"] is True
    front = next(wall for wall in payload["walls"] if wall["wall_type"] == "exterior" and wall["start"][1] == 45.0)
    assert len(front["source_ids"]) >= 1
    assert payload["levels"][0]["floor_y"] == 0.0
    assert payload["levels"][1]["floor_y"] == 11.0
    assert payload["roof"]["roof_type"] == "flat_parapet"
    assert len(payload["exterior"]["boundary_walls"]) == 4


def test_backend_scene_cuts_openings_from_host_walls():
    payload = CBM3DGenerator.generate_3d_scene_payload(build_model())
    for opening in payload["openings"]:
        overlaps = [
            segment
            for segment in payload["wall_segments"]
            if segment["wall_id"] == opening["wall_id"]
            and segment["start_offset"] < opening["offset_from_start"] + opening["width"] - 1e-3
            and segment["end_offset"] > opening["offset_from_start"] + 1e-3
            and segment["bottom"] < opening["sill_height"] + opening["height"] - 1e-3
            and segment["top"] > opening["sill_height"] + 1e-3
        ]
        assert overlaps == []
    window = next(opening for opening in payload["openings"] if opening["opening_type"] == "window")
    assert any(
        segment["wall_id"] == window["wall_id"]
        and segment["bottom"] == 0.0
        and segment["top"] == window["sill_height"]
        for segment in payload["wall_segments"]
    )
    assert any(
        segment["wall_id"] == window["wall_id"]
        and segment["bottom"] == window["sill_height"] + window["height"]
        and segment["top"] == 11.0
        for segment in payload["wall_segments"]
    )


def test_backend_scene_generates_connected_stairs():
    payload = CBM3DGenerator.generate_3d_scene_payload(build_model())
    stair = payload["stairs"][0]
    assert stair["base_elevation"] == 0.0
    assert stair["top_elevation"] == 11.0
    assert len(stair["steps"]) == stair["riser_count"] == 20
    assert stair["steps"][-1]["elevation"] == pytest.approx(10.85)


def test_backend_save_reload_round_trip_preserves_scene():
    cbm = build_model()
    reloaded = CBMAdapter.deserialize(CBMAdapter.serialize(cbm))
    assert CBM3DGenerator.generate_3d_scene_payload(reloaded) == CBM3DGenerator.generate_3d_scene_payload(cbm)


@pytest.mark.parametrize("mutation", ["overflow", "missing_wall", "extra_height"])
def test_backend_scene_rejects_malformed_openings(mutation):
    cbm = build_model()
    opening = cbm.openings[0]
    if mutation == "overflow":
        opening.offset_from_start = 29.0
    elif mutation == "missing_wall":
        opening.wall_id = "wall_missing"
    else:
        opening.sill_height = 9.0
    with pytest.raises(ValueError):
        CBM3DGenerator.generate_3d_scene_payload(cbm)
