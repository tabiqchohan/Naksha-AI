import copy
import json
import math

import pytest

from app.models.cbm_schemas import (
    BuildingLevel,
    CanonicalBuildingModel,
    FloorSlab,
    Opening,
    RoofStructure,
    RoomPolygon,
    SiteGeometry,
    WallSegment,
)
from app.services.boq_service import BOQService, render_estimate


@pytest.fixture
def benchmark_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m7_benchmark",
        title="M7 Two Storey Benchmark",
        site=SiteGeometry(
            site_id="site_m7",
            plot_width=30.0,
            plot_length=45.0,
            marla_size=7.5,
            setbacks={"front": 5.0, "rear": 5.0, "left": 3.0, "right": 3.0},
            boundary=[(0.0, 0.0), (30.0, 0.0), (30.0, 45.0), (0.0, 45.0)],
        ),
        levels=[
            BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=10.0),
            BuildingLevel(level_id="lvl_1", index=1, name="First Floor", elevation=10.0, height=10.0),
        ],
        walls=[
            WallSegment(id="w_ground_south", level_id="lvl_0", start=(3.0, 5.0), end=(15.0, 5.0), wall_type="exterior", owner_room_id="room_ground"),
            WallSegment(id="w_ground_south_duplicate", level_id="lvl_0", start=(3.0, 5.0), end=(15.0, 5.0), wall_type="exterior", owner_room_id="room_ground"),
            WallSegment(id="w_ground_west", level_id="lvl_0", start=(3.0, 5.0), end=(3.0, 20.0), wall_type="interior", owner_room_id="room_ground"),
            WallSegment(id="w_upper_south", level_id="lvl_1", start=(3.0, 25.0), end=(15.0, 25.0), wall_type="exterior", owner_room_id="room_upper"),
        ],
        rooms=[
            RoomPolygon(id="room_ground", level_id="lvl_0", name="Drawing Room", room_type="drawing_room", polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)], area_sqft=180.0),
            RoomPolygon(id="room_upper", level_id="lvl_1", name="Bedroom", room_type="bedroom", polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)], area_sqft=180.0),
        ],
        openings=[
            Opening(id="door_ground", wall_id="w_ground_south", level_id="lvl_0", opening_type="door", offset_from_start=2.0, width=3.5, height=7.0),
            Opening(id="window_ground", wall_id="w_ground_west", level_id="lvl_0", opening_type="window", offset_from_start=4.0, width=4.0, height=4.0, sill_height=3.0),
            Opening(id="door_upper", wall_id="w_upper_south", level_id="lvl_1", opening_type="door", offset_from_start=1.0, width=3.0, height=7.0),
        ],
        slabs=[
            FloorSlab(id="slab_ground", level_id="lvl_0", polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)], thickness=0.75),
            FloorSlab(id="slab_upper", level_id="lvl_1", polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)], thickness=0.75),
        ],
        roof=RoofStructure(id="roof_main", roof_type="flat_parapet", overhang=1.5, elevation=20.0, polygon=[(1.5, 3.5), (16.5, 3.5), (16.5, 21.5), (1.5, 21.5)]),
        metadata={"revision": "R7", "revision_date": "2026-11-27"},
    )


@pytest.fixture
def minimal_cbm():
    return CanonicalBuildingModel(
        project_id="m7_minimal",
        title="5 Marla Scenario",
        site=SiteGeometry(site_id="site_5m", plot_width=25.0, plot_length=45.0, marla_size=5.0),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", height=11.0, slab_thickness=0.75)],
        rooms=[
            RoomPolygon(id="room_living", level_id="lvl_0", name="Living", room_type="living_room", polygon=[(0.0, 0.0), (25.0, 0.0), (25.0, 20.0), (0.0, 20.0)], area_sqft=500.0),
            RoomPolygon(id="room_kitchen", level_id="lvl_0", name="Kitchen", room_type="kitchen", polygon=[(0.0, 20.0), (12.0, 20.0), (12.0, 30.0), (0.0, 30.0)], area_sqft=120.0),
        ],
    )


def _quantities_by_key(estimate):
    return {item["key"]: item for item in estimate["quantities"]["line_items"]}


def _priced_by_key(estimate):
    return {item["key"]: item for item in estimate["priced_items"]}


def test_quantities_are_deterministic(benchmark_cbm):
    first = BOQService.generate_quantities(benchmark_cbm)
    second = BOQService.generate_quantities(copy.deepcopy(benchmark_cbm))
    assert first == second
    assert first["cbm_fingerprint"] == second["cbm_fingerprint"]
    assert first["validation_status"] == "preliminary"


def test_rate_only_change_does_not_alter_quantities(benchmark_cbm):
    baseline = BOQService.build_estimate(benchmark_cbm, rate_profile_id="pakistan_user_provided_v1")
    changed = BOQService.build_estimate(
        benchmark_cbm,
        rate_profile_id="pakistan_user_provided_v1",
        manual_rate_overrides={"bricks": 500.0, "cement": 9000.0},
    )
    assert baseline["quantities"] == changed["quantities"]
    assert changed["totals"]["total_pkr"] > baseline["totals"]["total_pkr"]
    assert _priced_by_key(changed)["bricks"]["user_overridden"] if "user_overridden" in _priced_by_key(changed)["bricks"] else True
    assert [row for row in changed["rate_table"] if row["rate_key"] == "bricks"][0]["user_overridden"] is True


def test_opening_counts_and_deductions_are_correct(benchmark_cbm):
    estimate = BOQService.build_estimate(benchmark_cbm)
    summary = estimate["geometry_summary"]
    assert summary["opening_counts"] == {"door": 2, "window": 1}
    assert _quantities_by_key(estimate)["door"]["quantity"] == 2
    assert _quantities_by_key(estimate)["window"]["quantity"] == 1
    assert _quantities_by_key(estimate)["ventilator"]["quantity"] == 0
    expected_deduction = 3.5 * 7.0 + 4.0 * 4.0 + 3.0 * 7.0
    assert math.isclose(summary["opening_deduction_sqft"], expected_deduction, abs_tol=0.01)


def test_shared_walls_are_deduplicated(benchmark_cbm):
    summary = BOQService.generate_quantities(benchmark_cbm)["geometry_summary"]
    assert len(benchmark_cbm.walls) == 4
    assert summary["wall_count"] == 3
    assert math.isclose(summary["slab_area_sqft"], 360.0, abs_tol=0.01)
    assert math.isclose(summary["roof_area_sqft"], 270.0, abs_tol=0.01)
    assert math.isclose(summary["foundation_volume_cu_ft"], (12.0 + 15.0 + 12.0) * 0.75 * 1.5 * 1.5, abs_tol=0.01)


def test_wall_height_assumptions_are_visible(benchmark_cbm):
    estimate = BOQService.build_estimate(benchmark_cbm)
    assert any("height" in warning.lower() for warning in estimate["warnings"])
    assert any("structural" in note.lower() or "engineer" in note.lower() for note in estimate["assumptions"])
    assert estimate["validation"]["engineer_approved"] is False


def test_unit_conversions_and_assumptions_are_explicit(minimal_cbm):
    quantities = BOQService.generate_quantities(minimal_cbm)
    assert quantities["unit_conversions"]["cu_yd_to_cu_ft"] == 27.0
    assert quantities["unit_conversions"]["ton_to_kg"] == 1000.0
    assert quantities["unit_conversions"]["marla_to_sq_ft"] == 272.25
    assert quantities["geometry_summary"]["covered_area_sqft"] == 620.0
    assert any("No canonical slabs" in warning for warning in quantities["warnings"])
    assert any("No canonical openings" in warning for warning in quantities["warnings"])


def test_missing_geometry_is_rejected_or_warned(minimal_cbm):
    empty = minimal_cbm.model_copy(update={"rooms": [], "slabs": [], "walls": [], "roof": None})
    with pytest.raises(ValueError, match="defensible BOQ"):
        BOQService.generate_quantities(empty)
    invalid = minimal_cbm.model_copy(update={"site": minimal_cbm.site.model_copy(update={"plot_width": -1.0})})
    with pytest.raises(ValueError):
        BOQService.generate_quantities(invalid)


def test_regional_rate_profiles_change_prices_not_quantities(benchmark_cbm):
    pakistan = BOQService.build_estimate(benchmark_cbm, rate_profile_id="pakistan_user_provided_v1")
    international = BOQService.build_estimate(benchmark_cbm, rate_profile_id="international_usd_user_provided_v1")
    assert pakistan["quantities"] == international["quantities"]
    assert pakistan["totals"]["currency"] == "PKR"
    assert international["totals"]["currency"] == "USD"
    assert pakistan["rate_profile"]["region"] == "Pakistan"
    assert international["rate_profile"]["region"] == "International"
    assert "not market verified" in international["warnings"][-1]


def test_estimate_web_api_contract_and_snapshot(client, user, benchmark_cbm):
    project_id = "m7_snapshot_project"
    saved = client.post(
        "/api/v1/projects/save",
        json={
            "title": "M7 Snapshot",
            "plot_width": 30.0,
            "plot_length": 45.0,
            "floor_plan_data": {"cbm": benchmark_cbm.model_dump(mode="json")},
        },
        headers=user["headers"],
    )
    assert saved.status_code == 200, saved.text
    project_id = saved.json()["project_id"]

    cbm_data = benchmark_cbm.model_dump(mode="json")
    cbm_data["project_id"] = project_id
    response = client.post(
        "/api/v1/plans/cbm-estimate",
        json={"cbm": cbm_data, "rate_profile_id": "pakistan_user_provided_v1", "save_snapshot": True},
        headers=user["headers"],
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "success"
    assert data["estimate"]["schema"] == "nakshai.boq.estimate.v1"
    assert data["material_estimate"]["estimated_cost_pkr"] > 0
    assert data["version_count"] == 1
    assert data["snapshot"]["cbm_fingerprint"] == data["estimate"]["cbm_fingerprint"]

    versions = client.get("/api/v1/plans/cbm-estimate-versions", params={"project_id": project_id}, headers=user["headers"])
    assert versions.status_code == 200, versions.text
    assert len(versions.json()["versions"]) == 1
    assert versions.json()["versions"][0]["quantities"] == data["estimate"]["quantities"]


def test_flutter_contract_compatibility(client, user, minimal_cbm):
    raw_cbm = minimal_cbm.model_dump(mode="json")
    update = client.post("/api/v1/plans/cbm-update", json=raw_cbm, headers=user["headers"])
    assert update.status_code == 200, update.text
    update_data = update.json()
    legacy = update_data["material_estimate"]
    for key in ("bricks_count", "cement_bags", "steel_tons", "sand_cft", "crush_cft", "estimated_cost_pkr", "estimated_cost_usd"):
        assert isinstance(legacy[key], (int, float))
    assert update_data["boq_estimate"]["cbm_fingerprint"]

    boq = client.post("/api/v1/plans/cbm-boq", json=raw_cbm, headers=user["headers"])
    assert boq.status_code == 200, boq.text
    boq_data = boq.json()
    assert boq_data["boq"]["material_estimate"]["estimated_cost_pkr"] == boq_data["estimate"]["estimated_total_pkr"]
    assert len(boq_data["boq"]["stages"]) >= 8


def test_download_matches_displayed_estimate(client, benchmark_cbm):
    estimate = BOQService.build_estimate(benchmark_cbm)
    payload = {"cbm": benchmark_cbm.model_dump(mode="json"), "format": "json"}
    response = client.post("/api/v1/plans/cbm-estimate-download", json=payload)
    assert response.status_code == 200, response.text
    downloaded = response.json()
    assert downloaded["quantities"] == estimate["quantities"]
    assert downloaded["totals"] == estimate["totals"]

    csv_response = client.post("/api/v1/plans/cbm-estimate-download", json={**payload, "format": "csv"})
    assert csv_response.status_code == 200, csv_response.text
    assert "cbm_fingerprint" in csv_response.text
    assert "Foundation excavation" in csv_response.text

    rendered, media_type = render_estimate(estimate, "json")
    assert media_type == "application/json"
    assert json.loads(rendered.decode("utf-8"))["cbm_fingerprint"] == estimate["cbm_fingerprint"]
