import hashlib
import io
import json
import math
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
EVIDENCE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_ROOT))

import ezdxf

from app.services.architectural_drawing_service import ArchitecturalDrawingService
from tests.test_m6_drawings_exports import _dxf_lines, _line_matches, _point_on_segment, benchmark_cbm


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def point_distance(first, second):
    return math.hypot(first[0] - second[0], first[1] - second[1])


cbm = benchmark_cbm.__wrapped__()
payload = ArchitecturalDrawingService.generate_drawings_payload(cbm)
sources = {
    "m6_benchmark_drawings.pdf": ArchitecturalDrawingService.generate_architectural_pdf(cbm),
    "m6_benchmark_drawings.dxf": ArchitecturalDrawingService.generate_dxf(cbm),
    "m6_benchmark_drawings.png": ArchitecturalDrawingService.generate_drawing_image(cbm),
    "m6_benchmark_project_data.json": ArchitecturalDrawingService.generate_project_export(cbm),
}
for name, content in sources.items():
    (EVIDENCE_DIR / name).write_bytes(content)

wall_map = {wall.id: wall for wall in cbm.walls}
max_wall_deviation = 0.0
for level in payload["levels"]:
    for wall in level["walls"]:
        source = wall_map[wall["id"]]
        max_wall_deviation = max(
            max_wall_deviation,
            point_distance(tuple(wall["start"]), tuple(source.start)),
            point_distance(tuple(wall["end"]), tuple(source.end)),
        )

max_opening_deviation = 0.0
for level in payload["levels"]:
    for opening in level["openings"]:
        wall = wall_map[opening["wall_id"]]
        expected_start = _point_on_segment(tuple(wall.start), tuple(wall.end), opening["offset"])
        expected_end = _point_on_segment(
            tuple(wall.start), tuple(wall.end), opening["offset"] + opening["width"]
        )
        max_opening_deviation = max(
            max_opening_deviation,
            point_distance(tuple(opening["start"]), expected_start),
            point_distance(tuple(opening["end"]), expected_end),
        )

document = ezdxf.read(io.StringIO(sources["m6_benchmark_drawings.dxf"].decode("utf-8")))
door_lines = _dxf_lines(document, "DOORS")
window_lines = _dxf_lines(document, "WINDOWS")
upper_door_lines = _dxf_lines(document, "L01_DOORS")
upper_window_lines = _dxf_lines(document, "L01_WINDOWS")
ground_wall_lines = _dxf_lines(document, "EXTERNAL_WALLS")
upper_wall_lines = _dxf_lines(document, "L01_EXTERNAL_WALLS")

opening_checks = []
for opening in cbm.openings:
    wall = wall_map[opening.wall_id]
    expected_start = _point_on_segment(tuple(wall.start), tuple(wall.end), opening.offset_from_start)
    expected_end = _point_on_segment(
        tuple(wall.start), tuple(wall.end), opening.offset_from_start + opening.width
    )
    base_layer = "DOORS" if opening.opening_type == "door" else "WINDOWS"
    layer = base_layer if opening.level_id == "lvl_0" else f"L01_{base_layer}"
    lines = {
        "DOORS": door_lines,
        "WINDOWS": window_lines,
        "L01_DOORS": upper_door_lines,
        "L01_WINDOWS": upper_window_lines,
    }[layer]
    opening_checks.append(
        {
            "opening_id": opening.id,
            "layer": layer,
            "expected_start": list(expected_start),
            "expected_end": list(expected_end),
            "matched": any(_line_matches(entity, expected_start, expected_end) for entity in lines),
        }
    )

manifest = {
    "schema": "nakshai.m6-evidence.v1",
    "benchmark": {
        "project_id": cbm.project_id,
        "title": cbm.title,
        "levels": len(cbm.levels),
        "walls": len(cbm.walls),
        "rooms": len(cbm.rooms),
        "openings": len(cbm.openings),
        "stairs": len(cbm.stairs),
    },
    "tolerance_ft": 0.01,
    "geometry_parity": {
        "max_wall_deviation_ft": round(max_wall_deviation, 9),
        "max_opening_deviation_ft": round(max_opening_deviation, 9),
        "pass": max_wall_deviation <= 0.01 and max_opening_deviation <= 0.01,
    },
    "dxf_entities": {
        "ground_external_wall_segments": len(ground_wall_lines),
        "upper_external_wall_segments": len(upper_wall_lines),
        "door_segments": len(door_lines),
        "window_segments": len(window_lines),
        "upper_door_segments": len(upper_door_lines),
        "upper_window_segments": len(upper_window_lines),
        "opening_checks": opening_checks,
    },
    "drawing_sheets": payload["sheets"],
    "revision": payload["revision"],
    "files": {
        name: {
            "bytes": len(content),
            "sha256": sha256_bytes(content),
        }
        for name, content in sources.items()
    },
}
(EVIDENCE_DIR / "m6_geometry_diff.json").write_text(
    json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
