import io
import json
import math
import re
import struct

import ezdxf
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.cbm_schemas import (
    BuildingLevel,
    CanonicalBuildingModel,
    CeilingPanel,
    FloorSlab,
    MaterialReference,
    Opening,
    RoofStructure,
    RoomPolygon,
    SiteGeometry,
    StairFlight,
    WallSegment,
)
from app.services.architectural_drawing_service import ArchitecturalDrawingService

client = TestClient(app)


@pytest.fixture
def benchmark_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m6_benchmark",
        title="M6 Two Storey Benchmark",
        description="Valid multi-storey CBM for drawings and exports",
        site=SiteGeometry(
            site_id="site_m6",
            plot_width=30.0,
            plot_length=45.0,
            marla_size=7.5,
            setbacks={"front": 5.0, "rear": 5.0, "left": 3.0, "right": 3.0},
            boundary=[(0.0, 0.0), (30.0, 0.0), (30.0, 45.0), (0.0, 45.0)],
            orientation="south",
            metadata={"source": "m6_test_fixture"},
        ),
        levels=[
            BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=10.0),
            BuildingLevel(level_id="lvl_1", index=1, name="First Floor", elevation=10.0, height=10.0),
        ],
        walls=[
            WallSegment(
                id="w_ground_south",
                level_id="lvl_0",
                start=(3.0, 5.0),
                end=(15.0, 5.0),
                wall_type="exterior",
                owner_room_id="room_ground",
            ),
            WallSegment(
                id="w_ground_south_duplicate",
                level_id="lvl_0",
                start=(3.0, 5.0),
                end=(15.0, 5.0),
                wall_type="exterior",
                owner_room_id="room_ground",
            ),
            WallSegment(
                id="w_ground_west",
                level_id="lvl_0",
                start=(3.0, 5.0),
                end=(3.0, 20.0),
                wall_type="interior",
                owner_room_id="room_ground",
            ),
            WallSegment(
                id="w_upper_south",
                level_id="lvl_1",
                start=(3.0, 25.0),
                end=(15.0, 25.0),
                wall_type="exterior",
                owner_room_id="room_upper",
            ),
        ],
        rooms=[
            RoomPolygon(
                id="room_ground",
                level_id="lvl_0",
                name="Drawing Room",
                room_type="drawing_room",
                polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)],
                area_sqft=180.0,
                dimensions={"width": 12.0, "length": 15.0},
            ),
            RoomPolygon(
                id="room_upper",
                level_id="lvl_1",
                name="Bedroom",
                room_type="bedroom",
                polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)],
                area_sqft=180.0,
                dimensions={"width": 12.0, "length": 15.0},
            ),
        ],
        openings=[
            Opening(
                id="door_ground",
                wall_id="w_ground_south",
                level_id="lvl_0",
                opening_type="door",
                offset_from_start=2.0,
                width=3.5,
                height=7.0,
            ),
            Opening(
                id="window_ground",
                wall_id="w_ground_west",
                level_id="lvl_0",
                opening_type="window",
                offset_from_start=4.0,
                width=4.0,
                height=4.0,
                sill_height=3.0,
            ),
            Opening(
                id="door_upper",
                wall_id="w_upper_south",
                level_id="lvl_1",
                opening_type="door",
                offset_from_start=1.0,
                width=3.0,
                height=7.0,
            ),
        ],
        slabs=[
            FloorSlab(
                id="slab_ground",
                level_id="lvl_0",
                polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)],
                thickness=0.75,
            ),
            FloorSlab(
                id="slab_upper",
                level_id="lvl_1",
                polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)],
                thickness=0.75,
            ),
        ],
        ceilings=[
            CeilingPanel(
                id="ceiling_ground",
                level_id="lvl_0",
                polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)],
                thickness=0.5,
            ),
            CeilingPanel(
                id="ceiling_upper",
                level_id="lvl_1",
                polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)],
                thickness=0.5,
            ),
        ],
        stairs=[
            StairFlight(
                id="stair_main",
                level_id="lvl_0",
                target_level_id="lvl_1",
                start_point=(20.0, 5.0),
                end_point=(20.0, 20.0),
                width=4.0,
                riser_count=18,
                rise=10.0,
                run=15.0,
                tread_count=17,
                connected_level_ids=["lvl_0", "lvl_1"],
                connection_id="stair_connection_main",
            )
        ],
        roof=RoofStructure(
            id="roof_main",
            roof_type="flat_parapet",
            overhang=1.5,
            pitch_angle=0.0,
            elevation=20.0,
            polygon=[(1.5, 3.5), (16.5, 3.5), (16.5, 21.5), (1.5, 21.5)],
        ),
        materials=[MaterialReference(material_id="brick", name="Brick", category="masonry")],
        metadata={"revision": "R7", "revision_date": "2026-11-27"},
    )


def _point_on_segment(start, end, distance):
    length = math.hypot(end[0] - start[0], end[1] - start[1])
    return (
        start[0] + (end[0] - start[0]) / length * distance,
        start[1] + (end[1] - start[1]) / length * distance,
    )


def _assert_close(actual, expected, tolerance=0.01):
    assert math.isclose(float(actual), float(expected), abs_tol=tolerance)


def _dxf_lines(document, layer):
    return [
        entity
        for entity in document.modelspace()
        if entity.dxftype() == "LINE" and entity.dxf.layer == layer
    ]


def _line_matches(entity, start, end, tolerance=0.01):
    actual_start = (entity.dxf.start.x, entity.dxf.start.y)
    actual_end = (entity.dxf.end.x, entity.dxf.end.y)
    return (
        _point_distance(actual_start, start) <= tolerance
        and _point_distance(actual_end, end) <= tolerance
    ) or (
        _point_distance(actual_start, end) <= tolerance
        and _point_distance(actual_end, start) <= tolerance
    )


def _point_distance(first, second):
    return math.hypot(first[0] - second[0], first[1] - second[1])


def test_payload_geometry_parity_and_shared_wall_dedupe(benchmark_cbm):
    original = benchmark_cbm.model_dump(mode="json")
    payload = ArchitecturalDrawingService.generate_drawings_payload(benchmark_cbm)

    assert payload["schema"] == "nakshai.drawings.v1"
    assert payload["source_of_truth"] == "canonical_building_model"
    assert benchmark_cbm.model_dump(mode="json") == original
    assert len(payload["levels"]) == 2
    assert [sheet["title"] for sheet in payload["sheets"]].count("GROUND FLOOR PLAN") == 1
    assert "FIRST FLOOR PLAN" in [sheet["title"] for sheet in payload["sheets"]]
    assert "ROOF PLAN" in [sheet["title"] for sheet in payload["sheets"]]

    ground = payload["levels"][0]
    assert len(ground["walls"]) == 2
    ground_wall = next(wall for wall in ground["walls"] if wall["id"] == "w_ground_south")
    original_wall = next(wall for wall in benchmark_cbm.walls if wall.id == "w_ground_south")
    _assert_close(ground_wall["start"][0], original_wall.start[0])
    _assert_close(ground_wall["end"][1], original_wall.end[1])
    _assert_close(ground_wall["length_ft"], 12.0)

    opening = next(item for item in ground["openings"] if item["id"] == "door_ground")
    expected_start = _point_on_segment(tuple(original_wall.start), tuple(original_wall.end), 2.0)
    expected_end = _point_on_segment(tuple(original_wall.start), tuple(original_wall.end), 5.5)
    _assert_close(opening["start"][0], expected_start[0])
    _assert_close(opening["start"][1], expected_start[1])
    _assert_close(opening["end"][0], expected_end[0])
    _assert_close(opening["end"][1], expected_end[1])
    assert opening["wall_id"] == original_wall.id


def test_payload_schedules_elevations_sections_and_setbacks(benchmark_cbm):
    payload = ArchitecturalDrawingService.generate_drawings_payload(benchmark_cbm)

    assert [item["id"] for item in payload["schedules"]["doors"]] == ["door_ground", "door_upper"]
    assert [item["id"] for item in payload["schedules"]["windows"]] == ["window_ground"]
    assert [room["id"] for room in payload["schedules"]["rooms"]] == ["room_ground", "room_upper"]
    assert payload["schedules"]["total_building_area_sqft"] == pytest.approx(360.0)
    assert payload["site"]["boundary"] == [[0.0, 0.0], [30.0, 0.0], [30.0, 45.0], [0.0, 45.0]]
    assert payload["site"]["setbacks"]["values"] == {"front": 5.0, "rear": 5.0, "left": 3.0, "right": 3.0}
    assert payload["site"]["setbacks"]["polygon"] == [
        [3.0, 5.0],
        [27.0, 5.0],
        [27.0, 40.0],
        [3.0, 40.0],
    ]
    assert [level["elevation"] for level in payload["elevations"]["front"]["level_elevations"]] == [0.0, 10.0]
    assert payload["sections"]["longitudinal_section_aa"]["cutting_plane"] == "X = 15.0 ft (North-South)"
    assert payload["stair_details"][0]["riser_count"] == 18
    assert payload["revision"]["revision"] == "R7"
    assert payload["revision"]["date"] == "2026-11-27"


def test_pdf_contains_all_sheets_labels_and_is_deterministic(benchmark_cbm):
    first = ArchitecturalDrawingService.generate_architectural_pdf(benchmark_cbm)
    second = ArchitecturalDrawingService.generate_architectural_pdf(benchmark_cbm)

    assert first.startswith(b"%PDF")
    assert first == second
    assert len(first) > 10000
    assert len(re.findall(rb"/Type\s*/Page(?!s)", first)) == 9
    for label in [
        b"SITE BOUNDARY AND SETBACKS",
        b"GROUND FLOOR PLAN",
        b"FIRST FLOOR PLAN",
        b"ROOF PLAN",
        b"BUILDING ELEVATIONS",
        b"BUILDING SECTIONS",
        b"STAIRCASE DETAILS",
        b"DOOR AND WINDOW SCHEDULES",
        b"ROOM AND FLOOR AREA SCHEDULES",
        b"Rev: R7",
        b"Date: 2026-11-27",
        b"SCALE 1:100",
        b"door_ground",
    ]:
        assert label in first


def test_dxf_openings_use_actual_wall_offsets_and_geometry_is_deterministic(benchmark_cbm):
    first = ArchitecturalDrawingService.generate_dxf(benchmark_cbm)
    second = ArchitecturalDrawingService.generate_dxf(benchmark_cbm)
    assert first == second

    document = ezdxf.read(io.StringIO(first.decode("utf-8")))
    wall = next(item for item in benchmark_cbm.walls if item.id == "w_ground_south")
    expected_opening_start = _point_on_segment(tuple(wall.start), tuple(wall.end), 2.0)
    expected_opening_end = _point_on_segment(tuple(wall.start), tuple(wall.end), 5.5)

    door_lines = _dxf_lines(document, "DOORS")
    assert any(_line_matches(entity, expected_opening_start, expected_opening_end) for entity in door_lines)

    window = next(item for item in benchmark_cbm.openings if item.id == "window_ground")
    host = next(item for item in benchmark_cbm.walls if item.id == window.wall_id)
    window_start = _point_on_segment(tuple(host.start), tuple(host.end), window.offset_from_start)
    window_end = _point_on_segment(tuple(host.start), tuple(host.end), window.offset_from_start + window.width)
    assert any(_line_matches(entity, window_start, window_end) for entity in _dxf_lines(document, "WINDOWS"))

    ground_wall_lines = _dxf_lines(document, "EXTERNAL_WALLS")
    assert len(ground_wall_lines) == 2
    assert not any(_line_matches(entity, tuple(wall.start), tuple(wall.end)) for entity in ground_wall_lines)
    assert any(
        _line_matches(entity, tuple(wall.start), expected_opening_start) for entity in ground_wall_lines
    )
    assert any(
        _line_matches(entity, expected_opening_end, tuple(wall.end)) for entity in ground_wall_lines
    )
    assert all(entity.dxf.start.x <= 30.01 and entity.dxf.end.x <= 30.01 for entity in ground_wall_lines)

    upper_wall_lines = _dxf_lines(document, "L01_EXTERNAL_WALLS")
    assert len(upper_wall_lines) == 2
    assert len(_dxf_lines(document, "L01_DOORS")) == 1

    boundary = [
        entity
        for entity in document.modelspace()
        if entity.dxftype() == "LWPOLYLINE" and entity.dxf.layer == "BOUNDARY"
    ]
    assert len(boundary) == 1
    boundary_points = [(point[0], point[1]) for point in boundary[0].get_points("xy")]
    assert boundary_points[0] == pytest.approx((0.0, 0.0))

    setbacks = [
        entity
        for entity in document.modelspace()
        if entity.dxftype() == "LWPOLYLINE" and entity.dxf.layer == "SETBACKS"
    ]
    assert len(setbacks) == 1
    setback_points = [(point[0], point[1]) for point in setbacks[0].get_points("xy")]
    assert setback_points[:3] == pytest.approx([(3.0, 5.0), (27.0, 5.0), (27.0, 40.0)])


def test_png_and_project_export_are_high_resolution_and_deterministic(benchmark_cbm):
    image_first = ArchitecturalDrawingService.generate_drawing_image(benchmark_cbm)
    image_second = ArchitecturalDrawingService.generate_drawing_image(benchmark_cbm)
    assert image_first.startswith(b"\x89PNG\r\n\x1a\n")
    assert image_first == image_second
    width, height = struct.unpack(">II", image_first[16:24])
    assert (width, height) == (3300, 2550)

    project_first = ArchitecturalDrawingService.generate_project_export(benchmark_cbm)
    project_second = ArchitecturalDrawingService.generate_project_export(benchmark_cbm)
    assert project_first == project_second
    document = json.loads(project_first)
    assert document["schema"] == "nakshai.project-export.v1"
    assert document["cbm"]["project_id"] == "m6_benchmark"
    assert document["drawings"]["revision"]["revision"] == "R7"


def test_canonical_export_api_accepts_cbm_and_rejects_invalid_models(benchmark_cbm, user):
    payload = {"cbm": benchmark_cbm.model_dump(mode="json")}
    headers = user["headers"]

    drawings = client.post("/api/v1/plans/cbm-drawings", json=payload, headers=headers)
    assert drawings.status_code == 200, drawings.text
    assert drawings.json()["drawings"]["project_id"] == "m6_benchmark"

    pdf = client.post("/api/v1/plans/cbm-export-pdf", json=payload, headers=headers)
    assert pdf.status_code == 200, pdf.text
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    dxf = client.post("/api/v1/plans/cbm-export-dxf", json=payload, headers=headers)
    assert dxf.status_code == 200, dxf.text
    assert dxf.headers["content-type"] == "application/dxf"

    image = client.post("/api/v1/plans/cbm-export-image", json=payload, headers=headers)
    assert image.status_code == 200, image.text
    assert image.headers["content-type"] == "image/png"
    assert image.content.startswith(b"\x89PNG")

    project = client.post("/api/v1/plans/cbm-export-project", json=payload, headers=headers)
    assert project.status_code == 200, project.text
    assert project.headers["content-type"] == "application/json"
    assert json.loads(project.content)["cbm"]["project_id"] == "m6_benchmark"

    invalid = benchmark_cbm.model_dump(mode="json")
    invalid["openings"][0]["width"] = 1000.0
    rejected = client.post("/api/v1/plans/cbm-drawings", json={"cbm": invalid}, headers=headers)
    assert rejected.status_code == 400


def test_canonical_exports_require_authentication(benchmark_cbm):
    payload = {"cbm": benchmark_cbm.model_dump(mode="json")}
    for path in [
        "/api/v1/plans/cbm-drawings",
        "/api/v1/plans/cbm-export-pdf",
        "/api/v1/plans/cbm-export-dxf",
        "/api/v1/plans/cbm-export-image",
        "/api/v1/plans/cbm-export-project",
    ]:
        response = client.post(path, json=payload)
        assert response.status_code == 401


def test_saved_project_timestamp_is_used_for_revision_metadata(benchmark_cbm, user):
    cbm_data = benchmark_cbm.model_dump(mode="json")
    cbm_data["metadata"] = {}
    save_response = client.post(
        "/api/v1/projects/save",
        json={
            "title": benchmark_cbm.title,
            "building_type": "house",
            "floors": 2,
            "plot_width": benchmark_cbm.site.plot_width,
            "plot_length": benchmark_cbm.site.plot_length,
            "floor_plan_data": {"cbm": cbm_data},
        },
        headers=user["headers"],
    )
    assert save_response.status_code == 200, save_response.text
    saved_project_id = save_response.json()["project_id"]

    cbm_data["project_id"] = saved_project_id
    response = client.post(
        "/api/v1/plans/cbm-drawings",
        json={"cbm": cbm_data},
        headers=user["headers"],
    )
    assert response.status_code == 200, response.text
    revision = response.json()["drawings"]["revision"]
    assert revision["revision"] == "NOT PROVIDED"
    assert revision["source"] == "saved_project_record"
    assert revision["date"] != "NOT PROVIDED"
