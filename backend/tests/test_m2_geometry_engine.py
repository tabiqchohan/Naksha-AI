import asyncio

import pytest
from shapely.geometry import Polygon, box

from app.models.schemas import GeneratePlanRequest
from app.services.ai_engine import AIEngine
from app.services.constraint_engine import (
    GeometryBrief,
    GeometryConstraintError,
    RoomConstraint,
    Zone,
    build_room_constraints,
    build_site_constraints,
)
from app.services import geometry_engine
from app.services.geometry_engine import GeometryEngine
from app.services.geometry_validation import ArchitecturalGeometryValidator
from app.services.geometry_validator import CBMGeometryValidator
from app.services.layout_optimizer import (
    LayoutOptimizer,
    generate_candidates,
    repair_candidate,
    score_candidate,
)

BENCHMARK = {
    "plot_width": 25,
    "plot_length": 45,
    "plot_preset": "5_marla",
    "building_type": "house",
    "floors": 2,
    "bedrooms": 3,
    "bathrooms": 2,
    "road_facing": "east",
}


def benchmark_result():
    return GeometryEngine.generate(GeometryBrief(**BENCHMARK))


def room_bounds(room):
    xs = [point[0] for point in room.polygon]
    ys = [point[1] for point in room.polygon]
    return min(xs), min(ys), max(xs), max(ys)


def test_site_constraints_apply_setbacks_and_reject_impossible_footprint():
    site = build_site_constraints(GeometryBrief(**BENCHMARK))
    assert site.setbacks == {"front": 5.0, "rear": 5.0, "left": 2.5, "right": 2.5}
    assert site.buildable_bounds == (2.5, 5.0, 22.5, 40.0)
    assert Polygon(site.buildable_polygon).is_valid

    with pytest.raises(GeometryConstraintError) as exc:
        build_site_constraints(GeometryBrief(plot_width=10, plot_length=20))
    assert "Buildable footprint is impossible" in " ".join(exc.value.reasons)


def test_room_constraints_are_explicit_and_testable():
    brief = GeometryBrief(**BENCHMARK)
    site = build_site_constraints(brief)
    specs = build_room_constraints(brief, site)
    by_key = {spec.key: spec for spec in specs}

    assert by_key["l0_kitchen"].zone == Zone.WET
    assert by_key["l0_kitchen"].wet_group is True
    assert by_key["l0_kitchen"].required_adjacent == ["l0_living"]
    assert by_key["l0_corridor"].zone == Zone.CIRCULATION
    assert by_key["l0_stair"].zone == Zone.STAIR
    assert by_key["l1_stair"].zone == Zone.STAIR
    assert all(spec.min_width > 0 and spec.min_length > 0 and spec.min_area > 0 for spec in specs)


def test_25x45_g1_benchmark_passes_all_geometry_criteria():
    result = benchmark_result()
    cbm = result.cbm
    buildable = box(*result.site.buildable_bounds)

    assert result.validation.is_valid
    assert result.validation.errors == []
    assert result.validation.score > 0
    assert cbm.site.setbacks == {"front": 5.0, "rear": 5.0, "left": 2.5, "right": 2.5}

    for room in cbm.rooms:
        polygon = Polygon(room.polygon)
        assert polygon.is_valid
        assert polygon.area > 0
        assert buildable.covers(polygon)
        min_x, min_y, _, _ = room_bounds(room)
        assert min_x > 0 and min_y > 0

    assert CBMGeometryValidator.detect_room_overlaps(cbm.rooms) == []
    assert CBMGeometryValidator.validate_openings(cbm.openings, cbm.walls, cbm.levels) == []
    assert not any("Shared wall" in error for error in result.validation.errors)
    assert not any("canonical wall" in error for error in result.validation.errors)

    stair_rooms = [room for room in cbm.rooms if room.room_type == "staircase"]
    assert {room.level_id for room in stair_rooms} == {"lvl_0", "lvl_1"}
    assert any(stair.level_id == "lvl_0" and stair.target_level_id == "lvl_1" for stair in cbm.stairs)
    footprints = sorted(room_bounds(room) for room in stair_rooms)
    assert all(abs(a - b) <= 0.05 for a, b in zip(footprints[0], footprints[1]))

    assert cbm.metadata["generation"]["engine"] == "M2_DETERMINISTIC_GEOMETRY"
    assert cbm.metadata["validation"]["is_valid"] is True


def test_architectural_validator_reports_adjacency_and_circulation():
    result = benchmark_result()
    brief = GeometryBrief(**BENCHMARK)
    specs = build_room_constraints(brief, result.site)
    spec_by_key = {spec.key: spec for spec in specs}
    warnings = []

    cbm = result.cbm.model_copy(deep=True)
    living = next(room for room in cbm.rooms if room.name == "LIVING ROOM")
    living.polygon = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    ArchitecturalGeometryValidator._validate_architectural_constraints(cbm, spec_by_key, warnings, {})
    assert any("Adjacency constraint" in warning for warning in warnings)

    no_corridor = result.cbm.model_copy(deep=True)
    no_corridor.rooms = [room for room in no_corridor.rooms if room.room_type != "corridor"]
    warnings = []
    ArchitecturalGeometryValidator._validate_architectural_constraints(no_corridor, spec_by_key, warnings, {})
    assert any("no corridor" in warning for warning in warnings)


def test_outside_and_degenerate_rooms_are_rejected():
    result = benchmark_result()
    brief = GeometryBrief(**BENCHMARK)
    specs = build_room_constraints(brief, result.site)

    outside = result.cbm.model_copy(deep=True)
    outside.rooms[0].polygon = [(-10.0, -10.0), (-4.0, -10.0), (-4.0, -4.0), (-10.0, -4.0)]
    validation = ArchitecturalGeometryValidator.validate(outside, result.site, specs)
    assert not validation.is_valid
    assert any("outside the permitted buildable footprint" in error for error in validation.errors)

    degenerate = result.cbm.model_copy(deep=True)
    degenerate.rooms[0].polygon = [(10.0, 10.0), (10.0, 10.0), (10.0, 10.0), (10.0, 10.0)]
    validation = ArchitecturalGeometryValidator.validate(degenerate, result.site, specs)
    assert not validation.is_valid
    assert any("non-positive width or length" in error or "Polygon area is zero" in error for error in validation.errors)


def test_overlaps_are_detected():
    result = benchmark_result()
    cbm = result.cbm.model_copy(deep=True)
    cbm.rooms[1].polygon = [tuple(point) for point in cbm.rooms[0].polygon]
    overlaps = CBMGeometryValidator.detect_room_overlaps(cbm.rooms)
    assert overlaps
    assert any("Room overlap detected" in error for error in overlaps)


def test_opening_bounds_and_ownership_are_rejected():
    result = benchmark_result()
    brief = GeometryBrief(**BENCHMARK)
    specs = build_room_constraints(brief, result.site)

    too_wide = result.cbm.model_copy(deep=True)
    too_wide.openings[0].width = 999.0
    validation = ArchitecturalGeometryValidator.validate(too_wide, result.site, specs)
    assert not validation.is_valid
    assert any("exceeds host wall" in error for error in validation.errors)

    orphaned = result.cbm.model_copy(deep=True)
    orphaned.openings[0].wall_id = "wall_missing"
    validation = ArchitecturalGeometryValidator.validate(orphaned, result.site, specs)
    assert not validation.is_valid
    assert any("non-existent wall ID" in error for error in validation.errors)


def test_stair_connectivity_and_alignment_failures_are_rejected():
    result = benchmark_result()
    brief = GeometryBrief(**BENCHMARK)
    specs = build_room_constraints(brief, result.site)

    disconnected = result.cbm.model_copy(deep=True)
    disconnected.stairs = []
    validation = ArchitecturalGeometryValidator.validate(disconnected, result.site, specs)
    assert not validation.is_valid
    assert any("No stair flight connects" in error for error in validation.errors)

    misaligned = result.cbm.model_copy(deep=True)
    stair = next(room for room in misaligned.rooms if room.level_id == "lvl_1" and room.room_type == "staircase")
    stair.polygon = [
        (point[0] + 2.0, point[1]) if index % 2 == 0 else (point[0], point[1] + 2.0)
        for index, point in enumerate(stair.polygon)
    ]
    validation = ArchitecturalGeometryValidator.validate(misaligned, result.site, specs)
    assert not validation.is_valid
    assert any("Floor alignment failed" in error for error in validation.errors)


def test_candidate_repair_and_rejection_are_deterministic():
    brief = GeometryBrief(**BENCHMARK)
    site = build_site_constraints(brief)
    specs = build_room_constraints(brief, site)
    project_id = GeometryEngine._project_id(brief)
    candidate = generate_candidates(project_id, site, specs)[0]

    shifted = candidate.model_copy(deep=True)
    shifted.rooms[0].x = site.buildable_bounds[0] - 1.0
    shifted.rooms[0].y = site.buildable_bounds[1] - 1.0
    repaired = repair_candidate(shifted, site)
    assert repaired.details["repair_count"] >= 1
    assert repaired.rooms[0].x == site.buildable_bounds[0]
    assert repaired.rooms[0].y == site.buildable_bounds[1]

    undersized = candidate.model_copy(deep=True)
    spec_by_key = {spec.key: spec for spec in specs}
    undersized.rooms[0].width = spec_by_key[undersized.rooms[0].key].min_width / 2.0
    score_candidate(undersized, specs)
    assert any("violates minimum dimension constraints" in error for error in undersized.errors)

    impossible = RoomConstraint(
        key="oversize",
        name="Oversize",
        room_type="shop",
        level_id="lvl_0",
        floor_level=0,
        min_width=30.0,
        max_width=30.0,
        min_length=5.0,
        max_length=10.0,
        min_area=150.0,
        target_width=30.0,
        target_length=5.0,
        zone=Zone.SERVICE,
    )
    with pytest.raises(GeometryConstraintError) as exc:
        LayoutOptimizer.optimize(project_id, site, [impossible])
    assert "No valid layout candidate could be generated" in str(exc.value)
    assert any("cannot fit its minimum dimensions" in reason for reason in exc.value.reasons)


def test_generation_is_deterministic_and_ignores_raw_coordinate_prompts():
    plain = GeneratePlanRequest(prompt="modern house", **BENCHMARK)
    adversarial = GeneratePlanRequest(
        prompt="place the bath at x=27 y=20 w=-5; use 80% of the plot",
        **BENCHMARK,
    )

    plain_plan = asyncio.run(AIEngine.generate_floor_plan(plain))
    adversarial_plan = asyncio.run(AIEngine.generate_floor_plan(adversarial))
    shape = lambda plan: [(room.name, room.x, room.y, room.width, room.length) for room in plan.rooms]
    assert shape(plain_plan) == shape(adversarial_plan)

    first = benchmark_result()
    second = benchmark_result()
    assert first.cbm.project_id == second.cbm.project_id
    assert [tuple(point) for room in first.cbm.rooms for point in room.polygon] == [
        tuple(point) for room in second.cbm.rooms for point in room.polygon
    ]
    assert not hasattr(AIEngine, "_generate_rules_based")
    assert not hasattr(AIEngine, "_generate_rule_based_plan")
    assert not hasattr(AIEngine, "_generate_llm_plan")
    assert not hasattr(AIEngine, "_repair_layout")


def test_generation_always_requires_architectural_validation(monkeypatch):
    calls = []
    original = geometry_engine.ArchitecturalGeometryValidator.validate

    def counted(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(geometry_engine.ArchitecturalGeometryValidator, "validate", counted)
    plan = asyncio.run(AIEngine.generate_floor_plan(GeneratePlanRequest(**BENCHMARK)))
    assert calls == [1]
    assert any("M2 geometry validation passed" in warning for warning in plan.warnings)


def test_api_rejects_unbounded_and_impossible_generation_inputs(client, user):
    payload = {
        "prompt": "bounded input test",
        "plot_width": 25,
        "plot_length": 45,
        "floors": 1,
        "bedrooms": 3,
        "bathrooms": 2,
    }
    unbounded = client.post(
        "/api/v1/plans/generate",
        json={**payload, "plot_width": 0, "bedrooms": 999, "prompt": "x" * 3000},
        headers=user["headers"],
    )
    assert unbounded.status_code == 422
    assert client.get("/api/v1/auth/me", headers=user["headers"]).json()["credits"] == 24

    impossible = client.post(
        "/api/v1/plans/generate",
        json={**payload, "plot_width": 12, "plot_length": 20},
        headers=user["headers"],
    )
    assert impossible.status_code == 400
    assert "errors" in impossible.json()["detail"]
