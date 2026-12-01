import io
import json
import math
from hashlib import sha256
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from app.models.cbm_schemas import BuildingLevel, CanonicalBuildingModel, Opening, SiteGeometry, WallSegment
from app.services.cbm_adapter import CBMAdapter

DRAWINGS_SCHEMA_VERSION = "nakshai.drawings.v1"
SHEET_SIZE = "A3 landscape (16.5 x 11.7 in)"
DRAWING_SCALE = "1:100"
PT_PER_FT = 72.0 * 12.0 / 100.0
PNG_DPI = 300
PNG_PX_PER_FT = PNG_DPI * 12.0 / 100.0
GEOMETRY_TOLERANCE_FT = 0.01
NOT_PROVIDED = "NOT PROVIDED"
XDATA_APP_ID = "NAKSHAI_CBM"


Point = Tuple[float, float]
Interval = Tuple[float, float]


def _validate_cbm(cbm: CanonicalBuildingModel) -> None:
    errors = CBMAdapter.validate_cbm(cbm)
    if errors:
        raise ValueError("Invalid CBM: " + "; ".join(errors))


def _point(value: Sequence[float]) -> List[float]:
    return [float(value[0]), float(value[1])]


def _round(value: float, digits: int = 6) -> float:
    return round(float(value), digits)


def _sorted_levels(cbm: CanonicalBuildingModel) -> List[BuildingLevel]:
    return sorted(cbm.levels, key=lambda level: (level.index, level.level_id))


def _level_map(cbm: CanonicalBuildingModel) -> Dict[str, BuildingLevel]:
    return {level.level_id: level for level in cbm.levels}


def _wall_map(cbm: CanonicalBuildingModel) -> Dict[str, WallSegment]:
    return {wall.id: wall for wall in cbm.walls}


def _canonical_line_key(wall: WallSegment) -> str:
    first = (float(wall.start[0]), float(wall.start[1]))
    second = (float(wall.end[0]), float(wall.end[1]))
    ordered = tuple(sorted((first, second)))
    return f"{wall.level_id}|{ordered[0][0]:.6f},{ordered[0][1]:.6f}|{ordered[1][0]:.6f},{ordered[1][1]:.6f}"


def _deduplicate_walls(walls: Iterable[WallSegment]) -> List[WallSegment]:
    selected: Dict[str, WallSegment] = {}
    for wall in sorted(walls, key=lambda item: (item.level_id, item.start, item.end, item.id)):
        key = (
            f"{wall.level_id}|shared:{wall.shared_wall_id}"
            if wall.shared_wall_id
            else _canonical_line_key(wall)
        )
        current = selected.get(key)
        if current is None or (wall.wall_type == "exterior" and current.wall_type != "exterior"):
            selected[key] = wall
    return sorted(selected.values(), key=lambda item: (item.level_id, item.start, item.end, item.id))


def _wall_length(wall: WallSegment) -> float:
    return math.hypot(float(wall.end[0]) - float(wall.start[0]), float(wall.end[1]) - float(wall.start[1]))


def _wall_direction(wall: WallSegment) -> Point:
    length = _wall_length(wall)
    if length <= 0:
        raise ValueError(f"Wall '{wall.id}' has zero length.")
    return (
        (float(wall.end[0]) - float(wall.start[0])) / length,
        (float(wall.end[1]) - float(wall.start[1])) / length,
    )


def _point_on_wall(wall: WallSegment, distance: float) -> Point:
    dx, dy = _wall_direction(wall)
    return (
        float(wall.start[0]) + dx * distance,
        float(wall.start[1]) + dy * distance,
    )


def _opening_span(opening: Opening, wall: WallSegment) -> Dict[str, Any]:
    if opening.wall_id != wall.id:
        raise ValueError(f"Opening '{opening.id}' does not belong to wall '{wall.id}'.")
    length = _wall_length(wall)
    start = float(opening.offset_from_start)
    end = start + float(opening.width)
    if start < 0 or end > length + 1e-6:
        raise ValueError(f"Opening '{opening.id}' is outside host wall '{wall.id}'.")
    return {
        "id": opening.id,
        "wall_id": wall.id,
        "level_id": opening.level_id,
        "type": opening.opening_type,
        "offset": start,
        "width": float(opening.width),
        "height": float(opening.height),
        "sill_height": float(opening.sill_height),
        "start": _point(_point_on_wall(wall, start)),
        "end": _point(_point_on_wall(wall, min(end, length))),
    }


def _solid_intervals(wall: WallSegment, openings: Sequence[Opening]) -> List[Interval]:
    length = _wall_length(wall)
    spans: List[Interval] = []
    for opening in openings:
        if opening.wall_id != wall.id:
            continue
        start = max(0.0, float(opening.offset_from_start))
        end = min(length, start + float(opening.width))
        if end > start:
            spans.append((start, end))
    spans.sort()
    merged: List[Interval] = []
    for start, end in spans:
        if merged and start <= merged[-1][1] + 1e-9:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    solid: List[Interval] = []
    cursor = 0.0
    for start, end in merged:
        if start > cursor + 1e-9:
            solid.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < length - 1e-9:
        solid.append((cursor, length))
    return solid


def _segment_endpoints(wall: WallSegment, interval: Interval) -> Tuple[Point, Point]:
    return _point_on_wall(wall, interval[0]), _point_on_wall(wall, interval[1])


def _polygon_perimeter(points: Sequence[Sequence[float]]) -> float:
    if len(points) < 2:
        return 0.0
    total = 0.0
    for index, point in enumerate(points):
        next_point = points[(index + 1) % len(points)]
        total += math.hypot(float(next_point[0]) - float(point[0]), float(next_point[1]) - float(point[1]))
    return total


def _revision_metadata(
    cbm: CanonicalBuildingModel,
    project_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    metadata = dict(cbm.metadata or {})
    project_metadata = dict(project_metadata or {})
    revision = metadata.get("revision") or metadata.get("revision_number") or NOT_PROVIDED
    revision_date = (
        metadata.get("revision_date")
        or metadata.get("updated_at")
        or project_metadata.get("updated_at")
        or NOT_PROVIDED
    )
    source = "canonical_model_metadata"
    if revision_date == project_metadata.get("updated_at") and revision_date != NOT_PROVIDED and not (
        metadata.get("revision_date") or metadata.get("updated_at")
    ):
        source = "saved_project_record"
    elif not metadata:
        source = "canonical_model_without_revision_metadata"
    return {
        "revision": str(revision),
        "date": str(revision_date),
        "source": source,
        "schema_version": cbm.schema_version,
    }


def _fingerprint(cbm: CanonicalBuildingModel) -> str:
    serialized = json.dumps(CBMAdapter.serialize(cbm), sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _setback_geometry(site: SiteGeometry) -> Dict[str, Any]:
    front = float(site.setbacks.get("front", 0.0))
    rear = float(site.setbacks.get("rear", 0.0))
    left = float(site.setbacks.get("left", 0.0))
    right = float(site.setbacks.get("right", 0.0))
    polygon = [
        [left, front],
        [float(site.plot_width) - right, front],
        [float(site.plot_width) - right, float(site.plot_length) - rear],
        [left, float(site.plot_length) - rear],
    ]
    return {
        "source": "canonical_site.setbacks",
        "values": {
            "front": front,
            "rear": rear,
            "left": left,
            "right": right,
        },
        "polygon": polygon,
    }


def _sheet_list(cbm: CanonicalBuildingModel) -> List[Dict[str, Any]]:
    levels = _sorted_levels(cbm)
    sheets: List[Dict[str, Any]] = [
        {"number": "A-00", "title": "SITE BOUNDARY AND SETBACKS", "type": "site"},
    ]
    for index, level in enumerate(levels):
        number = "A-01" if index == 0 else f"A-{index + 1:02d}"
        plan_title = (
            f"{level.name.upper()} PLAN" if level.name.upper().endswith("FLOOR") else f"{level.name.upper()} FLOOR PLAN"
        )
        sheets.append(
            {
                "number": number,
                "title": plan_title,
                "type": "floor_plan",
                "level_id": level.level_id,
                "elevation": level.elevation,
            }
        )
    sheets.extend(
        [
            {"number": "A-R", "title": "ROOF PLAN", "type": "roof"},
            {"number": "A-E", "title": "BUILDING ELEVATIONS", "type": "elevations"},
            {"number": "A-S", "title": "BUILDING SECTIONS", "type": "sections"},
            {"number": "A-ST", "title": "STAIRCASE DETAILS", "type": "stairs"},
            {"number": "A-DS", "title": "DOOR AND WINDOW SCHEDULES", "type": "openings_schedule"},
            {"number": "A-AR", "title": "ROOM AND FLOOR AREA SCHEDULES", "type": "area_schedule"},
        ]
    )
    return sheets


class ArchitecturalDrawingService:
    @staticmethod
    def generate_drawings_payload(
        cbm: CanonicalBuildingModel,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        _validate_cbm(cbm)
        site = cbm.site
        levels = _sorted_levels(cbm)
        wall_map = _wall_map(cbm)
        levels_data: List[Dict[str, Any]] = []

        for level in levels:
            level_walls = _deduplicate_walls([wall for wall in cbm.walls if wall.level_id == level.level_id])
            level_openings = [op for op in cbm.openings if op.level_id == level.level_id]
            level_rooms = [room for room in cbm.rooms if room.level_id == level.level_id]
            level_stairs = [stair for stair in cbm.stairs if stair.level_id == level.level_id]
            level_slabs = [slab for slab in cbm.slabs if slab.level_id == level.level_id]
            level_ceilings = [ceiling for ceiling in cbm.ceilings if ceiling.level_id == level.level_id]

            room_schedules = []
            for room in level_rooms:
                room_schedules.append(
                    {
                        "id": room.id,
                        "level_id": room.level_id,
                        "name": room.name,
                        "room_type": room.room_type,
                        "area_sqft": float(room.area_sqft),
                        "perimeter_ft": _round(_polygon_perimeter(room.polygon)),
                        "polygon": [_point(point) for point in room.polygon],
                        "dimensions": dict(room.dimensions),
                        "color": room.color or NOT_PROVIDED,
                        "ceiling_height": room.ceiling_height if room.ceiling_height is not None else NOT_PROVIDED,
                    }
                )

            walls_data = []
            for wall in level_walls:
                host_openings = [op for op in level_openings if op.wall_id == wall.id]
                solid_intervals = []
                for interval in _solid_intervals(wall, host_openings):
                    start, end = _segment_endpoints(wall, interval)
                    solid_intervals.append(
                        {
                            "start_offset": _round(interval[0]),
                            "end_offset": _round(interval[1]),
                            "start": _point(start),
                            "end": _point(end),
                        }
                    )
                walls_data.append(
                    {
                        "id": wall.id,
                        "level_id": wall.level_id,
                        "shared_wall_id": wall.shared_wall_id or NOT_PROVIDED,
                        "is_shared": bool(wall.is_shared or wall.shared_wall_id),
                        "owner_room_id": wall.owner_room_id or NOT_PROVIDED,
                        "start": _point(wall.start),
                        "end": _point(wall.end),
                        "length_ft": _round(_wall_length(wall)),
                        "thickness": float(wall.thickness),
                        "height": float(wall.height),
                        "wall_type": wall.wall_type,
                        "solid_segments": solid_intervals,
                    }
                )

            openings_data = []
            for opening in level_openings:
                host_wall = wall_map.get(opening.wall_id)
                if host_wall is None:
                    raise ValueError(f"Opening '{opening.id}' references missing wall '{opening.wall_id}'.")
                span = _opening_span(opening, host_wall)
                openings_data.append(
                    {
                        **span,
                        "offset": _round(span["offset"]),
                        "width": _round(span["width"]),
                        "height": _round(span["height"]),
                        "sill_height": _round(span["sill_height"]),
                        "start": [_round(value) for value in span["start"]],
                        "end": [_round(value) for value in span["end"]],
                        "swing": opening.swing or NOT_PROVIDED,
                    }
                )

            levels_data.append(
                {
                    "level_id": level.level_id,
                    "index": level.index,
                    "name": level.name,
                    "elevation": float(level.elevation),
                    "height": float(level.height),
                    "floor_to_floor_height": float(level.floor_to_floor_height or level.height),
                    "slab_thickness": float(level.slab_thickness),
                    "total_area_sqft": _round(sum(room.area_sqft for room in level_rooms), 2),
                    "rooms": room_schedules,
                    "walls": walls_data,
                    "openings": openings_data,
                    "stairs": [
                        {
                            "id": stair.id,
                            "level_id": stair.level_id,
                            "target_level_id": stair.target_level_id,
                            "start": _point(stair.start_point),
                            "end": _point(stair.end_point),
                            "width": float(stair.width),
                            "riser_count": stair.riser_count,
                            "rise": stair.rise if stair.rise is not None else NOT_PROVIDED,
                            "run": stair.run if stair.run is not None else NOT_PROVIDED,
                            "tread_count": stair.tread_count if stair.tread_count is not None else NOT_PROVIDED,
                            "connection_id": stair.connection_id or NOT_PROVIDED,
                        }
                        for stair in level_stairs
                    ],
                    "slabs": [
                        {
                            "id": slab.id,
                            "level_id": slab.level_id,
                            "polygon": [_point(point) for point in slab.polygon],
                            "thickness": float(slab.thickness),
                        }
                        for slab in level_slabs
                    ],
                    "ceilings": [
                        {
                            "id": ceiling.id,
                            "level_id": ceiling.level_id,
                            "polygon": [_point(point) for point in ceiling.polygon],
                            "thickness": float(ceiling.thickness),
                        }
                        for ceiling in level_ceilings
                    ],
                }
            )

        doors: List[Dict[str, Any]] = []
        windows: List[Dict[str, Any]] = []
        other_openings: List[Dict[str, Any]] = []
        for level in levels_data:
            for opening in level["openings"]:
                item = {**opening, "level_name": level["name"]}
                if opening["type"] == "door":
                    doors.append(item)
                elif opening["type"] == "window":
                    windows.append(item)
                else:
                    other_openings.append(item)

        floor_area_schedule = [
            {
                "level_id": level["level_id"],
                "level_name": level["name"],
                "index": level["index"],
                "elevation": level["elevation"],
                "floor_area_sqft": level["total_area_sqft"],
                "room_count": len(level["rooms"]),
                "wall_count": len(level["walls"]),
                "opening_count": len(level["openings"]),
            }
            for level in levels_data
        ]

        boundary = [_point(point) for point in (site.boundary or [])]
        total_building_area = sum(level["total_area_sqft"] for level in levels_data)
        return {
            "schema": DRAWINGS_SCHEMA_VERSION,
            "source_of_truth": "canonical_building_model",
            "project_id": cbm.project_id,
            "title": cbm.title,
            "description": cbm.description or NOT_PROVIDED,
            "unit_system": cbm.unit_system,
            "coordinate_system": cbm.coordinate_system,
            "sheet_size": SHEET_SIZE,
            "drawing_scale": DRAWING_SCALE,
            "geometry_tolerance_ft": GEOMETRY_TOLERANCE_FT,
            "revision": _revision_metadata(cbm, project_metadata),
            "fingerprint": _fingerprint(cbm),
            "site": {
                "site_id": site.site_id,
                "plot_width": float(site.plot_width),
                "plot_length": float(site.plot_length),
                "total_area_sqft": float(site.total_area_sqft or site.plot_width * site.plot_length),
                "marla_size": site.marla_size if site.marla_size is not None else NOT_PROVIDED,
                "orientation": site.orientation or NOT_PROVIDED,
                "boundary": boundary,
                "setbacks": _setback_geometry(site),
            },
            "levels": levels_data,
            "sheets": _sheet_list(cbm),
            "elevations": ArchitecturalDrawingService._compute_orthographic_elevations(cbm),
            "sections": ArchitecturalDrawingService._compute_building_sections(cbm),
            "stair_details": [stair for level in levels_data for stair in level["stairs"]],
            "schedules": {
                "doors": doors,
                "windows": windows,
                "other_openings": other_openings,
                "rooms": [room for level in levels_data for room in level["rooms"]],
                "floor_areas": floor_area_schedule,
                "total_building_area_sqft": _round(total_building_area, 2),
            },
            "roof": cbm.roof.model_dump(mode="json") if cbm.roof else None,
        }

    @staticmethod
    def _compute_orthographic_elevations(cbm: CanonicalBuildingModel) -> Dict[str, Any]:
        levels = _sorted_levels(cbm)
        max_elevation = max([level.elevation + level.height for level in levels] or [11.0])
        if cbm.roof:
            max_elevation += float(cbm.roof.overhang or 0.0)
        wall_elements = []
        for wall in cbm.walls:
            level = _level_map(cbm).get(wall.level_id)
            wall_elements.append(
                {
                    "id": wall.id,
                    "level_id": wall.level_id,
                    "start": _point(wall.start),
                    "end": _point(wall.end),
                    "wall_type": wall.wall_type,
                    "base_elevation": float(level.elevation) if level else 0.0,
                    "height": float(level.height) if level else float(wall.height),
                }
            )
        opening_elements = []
        wall_map = _wall_map(cbm)
        for opening in cbm.openings:
            wall = wall_map.get(opening.wall_id)
            if wall is None:
                continue
            level = _level_map(cbm).get(opening.level_id)
            opening_elements.append(
                {
                    "id": opening.id,
                    "type": opening.opening_type,
                    "width": float(opening.width),
                    "height": float(opening.height),
                    "sill_height": float(opening.sill_height),
                    "absolute_base_elevation": (float(level.elevation) if level else 0.0)
                    + float(opening.sill_height),
                    "host_wall_id": wall.id,
                    "offset": float(opening.offset_from_start),
                }
            )
        base = {
            "view_axis_span_ft": float(cbm.site.plot_width),
            "max_height_ft": _round(max_elevation),
            "walls": wall_elements,
            "openings": opening_elements,
            "level_elevations": [
                {"level_id": level.level_id, "name": level.name, "elevation": level.elevation, "height": level.height}
                for level in levels
            ],
        }
        return {
            "front": {**base, "view": "South Elevation"},
            "rear": {**base, "view": "North Elevation"},
            "left": {**base, "view": "West Elevation", "view_axis_span_ft": float(cbm.site.plot_length)},
            "right": {**base, "view": "East Elevation", "view_axis_span_ft": float(cbm.site.plot_length)},
        }

    @staticmethod
    def _compute_building_sections(cbm: CanonicalBuildingModel) -> Dict[str, Any]:
        levels = _sorted_levels(cbm)
        levels_info = [
            {
                "level_id": level.level_id,
                "name": level.name,
                "elevation": float(level.elevation),
                "height": float(level.height),
                "slab_thickness": float(level.slab_thickness),
            }
            for level in levels
        ]
        mid_x = float(cbm.site.plot_width) / 2.0
        mid_y = float(cbm.site.plot_length) / 2.0
        longitudinal = []
        transverse = []
        for wall in cbm.walls:
            x1, y1 = float(wall.start[0]), float(wall.start[1])
            x2, y2 = float(wall.end[0]), float(wall.end[1])
            item = {
                "wall_id": wall.id,
                "level_id": wall.level_id,
                "thickness": float(wall.thickness),
                "start": _point(wall.start),
                "end": _point(wall.end),
            }
            if min(x1, x2) <= mid_x <= max(x1, x2):
                longitudinal.append(item)
            if min(y1, y2) <= mid_y <= max(y1, y2):
                transverse.append(item)
        return {
            "longitudinal_section_aa": {
                "cutting_plane": f"X = {_round(mid_x)} ft (North-South)",
                "levels": levels_info,
                "intersections": longitudinal,
            },
            "transverse_section_bb": {
                "cutting_plane": f"Y = {_round(mid_y)} ft (East-West)",
                "levels": levels_info,
                "intersections": transverse,
            },
        }

    @staticmethod
    def generate_project_export(
        cbm: CanonicalBuildingModel,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        payload = ArchitecturalDrawingService.generate_drawings_payload(cbm, project_metadata)
        document = {
            "schema": "nakshai.project-export.v1",
            "source_of_truth": "canonical_building_model",
            "drawings_schema": DRAWINGS_SCHEMA_VERSION,
            "fingerprint": payload["fingerprint"],
            "revision": payload["revision"],
            "cbm": CBMAdapter.serialize(cbm),
            "drawings": payload,
        }
        return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    @staticmethod
    def generate_architectural_pdf(
        cbm: CanonicalBuildingModel,
        add_watermark: bool = True,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A3, landscape
        from reportlab.pdfgen import canvas

        payload = ArchitecturalDrawingService.generate_drawings_payload(cbm, project_metadata)
        page_width, page_height = landscape(A3)
        buffer = io.BytesIO()
        pdf = canvas.Canvas(
            buffer,
            pagesize=landscape(A3),
            invariant=1,
            pageCompression=0,
        )
        pdf.setTitle(f"Naksha AI Drawing Set - {payload['project_id']}")
        pdf.setAuthor("Naksha AI Canonical Drawing Engine")
        pdf.setSubject("Architectural drawings derived from the canonical building model")

        levels = payload["levels"]
        if not levels:
            raise ValueError("CBM must contain at least one level for PDF export.")

        ArchitecturalDrawingService._pdf_site_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_plan_sheet(pdf, payload, levels[0], page_width, page_height, add_watermark)
        for level in levels[1:]:
            ArchitecturalDrawingService._pdf_plan_sheet(pdf, payload, level, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_roof_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_elevation_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_section_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_stair_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_schedule_sheet(pdf, payload, page_width, page_height, add_watermark)
        ArchitecturalDrawingService._pdf_area_sheet(pdf, payload, page_width, page_height, add_watermark)
        pdf.save()
        buffer.seek(0)
        return buffer.getvalue()

    @staticmethod
    def _pdf_base(
        pdf: Any,
        payload: Dict[str, Any],
        title: str,
        sheet_number: str,
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> Tuple[float, float, float, float]:
        from reportlab.lib import colors

        pdf.setFillColor(colors.white)
        pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)
        if add_watermark:
            pdf.saveState()
            pdf.setFillColor(colors.HexColor("#e2e8f0"))
            pdf.setFont("Helvetica-Bold", 48)
            pdf.setFillAlpha(0.35)
            pdf.translate(page_width / 2, page_height / 2)
            pdf.rotate(28)
            pdf.drawCentredString(0, 0, "NAKSHA AI - VERIFIED CBM EXPORT")
            pdf.restoreState()

        pdf.setStrokeColor(colors.HexColor("#0f172a"))
        pdf.setLineWidth(1.4)
        pdf.line(36, page_height - 62, page_width - 36, page_height - 62)
        pdf.setFillColor(colors.HexColor("#0f172a"))
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(40, page_height - 38, title)
        pdf.setFont("Helvetica", 9)
        pdf.drawRightString(page_width - 40, page_height - 38, f"SHEET {sheet_number}")
        pdf.drawString(40, page_height - 54, f"PROJECT: {payload['title']} | ID: {payload['project_id']}")
        pdf.drawRightString(page_width - 40, page_height - 54, f"SCALE {payload['drawing_scale']} | UNITS {payload['unit_system'].upper()}")

        block_top = 86
        pdf.setStrokeColor(colors.HexColor("#0f172a"))
        pdf.setLineWidth(1)
        pdf.rect(36, 24, page_width - 72, block_top - 24, fill=0, stroke=1)
        pdf.line(page_width - 390, 24, page_width - 390, block_top)
        pdf.line(page_width - 210, 24, page_width - 210, block_top)
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(46, 70, "NAKSHA AI ARCHITECTURAL DRAWING")
        pdf.setFont("Helvetica", 8)
        pdf.drawString(46, 56, f"Rev: {payload['revision']['revision']} | Date: {payload['revision']['date']}")
        pdf.drawString(46, 42, f"Revision source: {payload['revision']['source']}")
        pdf.drawString(46, 30, f"Model fingerprint: {payload['fingerprint'][:24]}")
        pdf.drawString(page_width - 380, 70, f"SHEET: {sheet_number}")
        pdf.drawString(page_width - 380, 56, f"SHEET SIZE: {payload['sheet_size']}")
        pdf.drawString(page_width - 380, 42, "SOURCE: VALIDATED CBM")
        pdf.drawString(page_width - 200, 70, f"PLOT: {payload['site']['plot_width']:.2f} x {payload['site']['plot_length']:.2f} FT")
        pdf.drawString(page_width - 200, 56, f"DRAWN: 1:100 ARCHITECTURAL")
        pdf.drawString(page_width - 200, 42, "GEOMETRY FROM CANONICAL ENTITIES")

        pdf.saveState()
        pdf.setStrokeColor(colors.HexColor("#0f172a"))
        pdf.setFillColor(colors.HexColor("#0f172a"))
        pdf.setLineWidth(1.2)
        arrow_x = page_width - 70
        arrow_y = page_height - 125
        pdf.line(arrow_x, arrow_y - 30, arrow_x, arrow_y)
        pdf.line(arrow_x, arrow_y, arrow_x - 5, arrow_y - 10)
        pdf.line(arrow_x, arrow_y, arrow_x + 5, arrow_y - 10)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawCentredString(arrow_x, arrow_y + 5, "N")
        pdf.restoreState()
        return 52, block_top + 16, page_width - 120, page_height - 150

    @staticmethod
    def _pdf_transform(
        payload: Dict[str, Any],
        box: Tuple[float, float, float, float],
    ) -> Tuple[float, float, float]:
        left, bottom, width, height = box
        xs = [point[0] for point in payload["site"]["boundary"]]
        ys = [point[1] for point in payload["site"]["boundary"]]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        origin_x = left + (width - (max_x - min_x) * PT_PER_FT) / 2
        origin_y = bottom + (height - (max_y - min_y) * PT_PER_FT) / 2
        return origin_x - min_x * PT_PER_FT, origin_y - min_y * PT_PER_FT, PT_PER_FT

    @staticmethod
    def _pdf_point(transform: Tuple[float, float, float], point: Sequence[float]) -> Tuple[float, float]:
        ox, oy, scale = transform
        return ox + float(point[0]) * scale, oy + float(point[1]) * scale

    @staticmethod
    def _pdf_draw_plan(
        pdf: Any,
        payload: Dict[str, Any],
        level: Optional[Dict[str, Any]],
        box: Tuple[float, float, float, float],
        show_rooms: bool = True,
    ) -> None:
        from reportlab.lib import colors

        transform = ArchitecturalDrawingService._pdf_transform(payload, box)
        boundary = payload["site"]["boundary"] + [payload["site"]["boundary"][0]]
        pdf.setStrokeColor(colors.HexColor("#111827"))
        pdf.setLineWidth(1.8)
        path = pdf.beginPath()
        for index, point in enumerate(boundary):
            x, y = ArchitecturalDrawingService._pdf_point(transform, point)
            if index == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        pdf.drawPath(path, stroke=1, fill=0)

        setback = payload["site"]["setbacks"]["polygon"]
        pdf.setStrokeColor(colors.HexColor("#2563eb"))
        pdf.setLineWidth(0.9)
        setback_path = pdf.beginPath()
        for index, point in enumerate(setback + [setback[0]]):
            x, y = ArchitecturalDrawingService._pdf_point(transform, point)
            if index == 0:
                setback_path.moveTo(x, y)
            else:
                setback_path.lineTo(x, y)
        pdf.drawPath(setback_path, stroke=1, fill=0)

        if level:
            if show_rooms:
                for room in level["rooms"]:
                    if len(room["polygon"]) < 3:
                        continue
                    pdf.setFillColor(colors.HexColor("#eff6ff"))
                    pdf.setStrokeColor(colors.HexColor("#93c5fd"))
                    pdf.setLineWidth(0.5)
                    room_path = pdf.beginPath()
                    for index, point in enumerate(room["polygon"] + [room["polygon"][0]]):
                        x, y = ArchitecturalDrawingService._pdf_point(transform, point)
                        if index == 0:
                            room_path.moveTo(x, y)
                        else:
                            room_path.lineTo(x, y)
                    pdf.drawPath(room_path, stroke=1, fill=1)
                    xs = [point[0] for point in room["polygon"]]
                    ys = [point[1] for point in room["polygon"]]
                    center_x, center_y = ArchitecturalDrawingService._pdf_point(
                        transform, (sum(xs) / len(xs), sum(ys) / len(ys))
                    )
                    pdf.setFillColor(colors.HexColor("#1e3a8a"))
                    pdf.setFont("Helvetica-Bold", 7)
                    pdf.drawCentredString(center_x, center_y + 4, str(room["name"])[:22])
                    pdf.setFont("Helvetica", 6)
                    pdf.drawCentredString(center_x, center_y - 6, f"{room['area_sqft']:.1f} sqft")

            for wall in level["walls"]:
                color = colors.HexColor("#111827") if wall["wall_type"] == "exterior" else colors.HexColor("#475569")
                pdf.setStrokeColor(color)
                pdf.setLineWidth(1.5 if wall["wall_type"] == "exterior" else 0.9)
                for segment in wall["solid_segments"]:
                    start = ArchitecturalDrawingService._pdf_point(transform, segment["start"])
                    end = ArchitecturalDrawingService._pdf_point(transform, segment["end"])
                    pdf.line(start[0], start[1], end[0], end[1])

            for opening in level["openings"]:
                pdf.setStrokeColor(colors.HexColor("#dc2626") if opening["type"] == "door" else colors.HexColor("#0891b2"))
                pdf.setLineWidth(1.8)
                start = ArchitecturalDrawingService._pdf_point(transform, opening["start"])
                end = ArchitecturalDrawingService._pdf_point(transform, opening["end"])
                pdf.line(start[0], start[1], end[0], end[1])
                pdf.setFillColor(colors.HexColor("#0f172a"))
                pdf.setFont("Helvetica", 5.5)
                pdf.drawString(start[0] + 2, start[1] + 2, opening["id"])

            for stair in level["stairs"]:
                pdf.setStrokeColor(colors.HexColor("#7c3aed"))
                pdf.setLineWidth(1.2)
                start = ArchitecturalDrawingService._pdf_point(transform, stair["start"])
                end = ArchitecturalDrawingService._pdf_point(transform, stair["end"])
                pdf.line(start[0], start[1], end[0], end[1])
                pdf.setFillColor(colors.HexColor("#7c3aed"))
                pdf.setFont("Helvetica", 6)
                pdf.drawString(start[0], start[1] - 8, f"STAIR {stair['id']}")

        pdf.setStrokeColor(colors.HexColor("#0f172a"))
        pdf.setLineWidth(0.6)
        plot = payload["site"]
        x0, y0 = ArchitecturalDrawingService._pdf_point(transform, (0, 0))
        x1, _ = ArchitecturalDrawingService._pdf_point(transform, (plot["plot_width"], 0))
        _, y1 = ArchitecturalDrawingService._pdf_point(transform, (0, plot["plot_length"]))
        pdf.drawString((x0 + x1) / 2 - 30, y0 - 18, f"{plot['plot_width']:.2f} FT")
        pdf.saveState()
        pdf.translate(x0 - 18, (y0 + y1) / 2)
        pdf.rotate(90)
        pdf.drawCentredString(0, 0, f"{plot['plot_length']:.2f} FT")
        pdf.restoreState()

        setbacks = plot["setbacks"]["values"]
        pdf.setFillColor(colors.HexColor("#334155"))
        pdf.setFont("Helvetica", 7)
        pdf.drawString(
            box[0],
            box[1] - 10,
            "SETBACKS FT - FRONT {front}, REAR {rear}, LEFT {left}, RIGHT {right}".format(**setbacks),
        )

    @staticmethod
    def _pdf_site_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "SITE BOUNDARY AND SETBACKS", "A-00", page_width, page_height, add_watermark
        )
        ArchitecturalDrawingService._pdf_draw_plan(pdf, payload, None, box, show_rooms=False)
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(box[0], box[1] + box[3] - 10, "CANONICAL SITE DATA")
        pdf.setFont("Helvetica", 8)
        y = box[1] + box[3] - 28
        site = payload["site"]
        for line in [
            f"SITE ID: {site['site_id']}",
            f"PLOT: {site['plot_width']:.2f} x {site['plot_length']:.2f} FT",
            f"AREA: {site['total_area_sqft']:.2f} SQFT",
            f"ORIENTATION: {site['orientation']}",
            f"BOUNDARY VERTICES: {len(site['boundary'])}",
            f"SETBACK SOURCE: {site['setbacks']['source']}",
        ]:
            pdf.drawString(box[0], y, line)
            y -= 14
        pdf.showPage()

    @staticmethod
    def _pdf_plan_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        level: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        sheet_number = "A-01" if level["index"] == 0 else f"A-{level['index'] + 1:02d}"
        level_name = level["name"].upper()
        sheet_title = f"{level_name} PLAN" if level_name.endswith("FLOOR") else f"{level_name} FLOOR PLAN"
        box = ArchitecturalDrawingService._pdf_base(
            pdf,
            payload,
            sheet_title,
            sheet_number,
            page_width,
            page_height,
            add_watermark,
        )
        ArchitecturalDrawingService._pdf_draw_plan(pdf, payload, level, box)
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(box[0], box[1] + box[3] - 10, "LEVEL SUMMARY")
        pdf.setFont("Helvetica", 8)
        y = box[1] + box[3] - 28
        for line in [
            f"LEVEL ID: {level['level_id']}",
            f"ELEVATION: {level['elevation']:.2f} FT",
            f"HEIGHT: {level['height']:.2f} FT",
            f"AREA: {level['total_area_sqft']:.2f} SQFT",
            f"ROOMS: {len(level['rooms'])}",
            f"WALLS: {len(level['walls'])}",
            f"OPENINGS: {len(level['openings'])}",
        ]:
            pdf.drawString(box[0], y, line)
            y -= 14
        pdf.showPage()

    @staticmethod
    def _pdf_roof_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "ROOF PLAN", "A-R", page_width, page_height, add_watermark
        )
        ArchitecturalDrawingService._pdf_draw_plan(pdf, payload, None, box, show_rooms=False)
        roof = payload["roof"]
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(box[0], box[1] + box[3] - 10, "ROOF DATA")
        pdf.setFont("Helvetica", 8)
        y = box[1] + box[3] - 28
        if roof:
            for line in [
                f"ROOF ID: {roof['id']}",
                f"TYPE: {roof['roof_type']}",
                f"OVERHANG: {roof['overhang']:.2f} FT",
                f"PITCH: {roof['pitch_angle']:.2f} DEG",
                f"ELEVATION: {roof['elevation'] if roof['elevation'] is not None else NOT_PROVIDED}",
            ]:
                pdf.drawString(box[0], y, line)
                y -= 14
        else:
            pdf.drawString(box[0], y, "NO ROOF STRUCTURE PROVIDED")
        pdf.showPage()

    @staticmethod
    def _pdf_elevation_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "BUILDING ELEVATIONS", "A-E", page_width, page_height, add_watermark
        )
        left, bottom, width, height = box
        elevations = payload["elevations"]
        views = ["front", "rear", "left", "right"]
        cell_width = width / 2
        cell_height = (height - 80) / 2
        for index, key in enumerate(views):
            view = elevations[key]
            col = index % 2
            row = index // 2
            x = left + col * cell_width
            y = bottom + (1 - row) * (cell_height + 80)
            pdf.setStrokeColor(colors.HexColor("#334155"))
            pdf.setLineWidth(1)
            pdf.rect(x, y, cell_width - 24, cell_height, fill=0, stroke=1)
            pdf.setFillColor(colors.HexColor("#1e3a8a"))
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(x + 4, y + cell_height + 6, view["view"].upper())
            scale_y = (cell_height - 30) / max(1.0, view["max_height_ft"])
            for level in view["level_elevations"]:
                line_y = y + float(level["elevation"]) * scale_y
                pdf.setStrokeColor(colors.HexColor("#94a3b8"))
                pdf.setLineWidth(0.5)
                pdf.line(x + 4, line_y, x + cell_width - 28, line_y)
                pdf.setFillColor(colors.HexColor("#475569"))
                pdf.setFont("Helvetica", 6)
                pdf.drawString(x + 6, line_y + 2, f"+{level['elevation']:.1f} FT {level['name']}")
            for wall in view["walls"][:12]:
                wx = x + 10 + (float(wall["start"][0]) % max(1.0, view["view_axis_span_ft"])) / max(
                    1.0, view["view_axis_span_ft"]
                ) * (cell_width - 50)
                pdf.setStrokeColor(colors.HexColor("#111827"))
                pdf.setLineWidth(1)
                pdf.line(wx, y + float(wall["base_elevation"]) * scale_y, wx, y + (float(wall["base_elevation"]) + float(wall["height"])) * scale_y)
            pdf.setFillColor(colors.HexColor("#334155"))
            pdf.setFont("Helvetica", 7)
            pdf.drawString(x + 4, y - 12, f"MAX HEIGHT: {view['max_height_ft']:.2f} FT")
        pdf.showPage()

    @staticmethod
    def _pdf_section_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "BUILDING SECTIONS", "A-S", page_width, page_height, add_watermark
        )
        left, bottom, width, height = box
        sections = payload["sections"]
        for index, key in enumerate(["longitudinal_section_aa", "transverse_section_bb"]):
            section = sections[key]
            x = left + index * (width / 2)
            y = bottom
            section_width = width / 2 - 24
            pdf.setStrokeColor(colors.HexColor("#334155"))
            pdf.setLineWidth(1)
            pdf.rect(x, y, section_width, height, fill=0, stroke=1)
            pdf.setFillColor(colors.HexColor("#1e3a8a"))
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(x + 6, y + height + 6, key.upper().replace("_", " "))
            pdf.setFont("Helvetica", 7)
            pdf.drawString(x + 6, y + height - 12, section["cutting_plane"])
            max_height = max([level["elevation"] + level["height"] for level in section["levels"]] or [11.0])
            scale = (height - 50) / max(1.0, max_height)
            for level in section["levels"]:
                level_y = y + float(level["elevation"]) * scale
                pdf.setStrokeColor(colors.HexColor("#111827"))
                pdf.setLineWidth(1.2)
                pdf.line(x + 12, level_y, x + section_width - 12, level_y)
                pdf.setFillColor(colors.HexColor("#475569"))
                pdf.setFont("Helvetica", 7)
                pdf.drawString(x + 14, level_y + 4, f"{level['name']} +{level['elevation']:.2f} FT")
            pdf.setFillColor(colors.HexColor("#7c3aed"))
            pdf.setFont("Helvetica", 7)
            pdf.drawString(x + 6, y + 10, f"INTERSECTED WALLS: {len(section['intersections'])}")
        pdf.showPage()

    @staticmethod
    def _pdf_stair_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "STAIRCASE DETAILS", "A-ST", page_width, page_height, add_watermark
        )
        left, bottom, width, height = box
        stairs = payload["stair_details"]
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(left, bottom + height - 10, "CANONICAL STAIR FLIGHTS")
        pdf.setFont("Helvetica", 8)
        y = bottom + height - 30
        if not stairs:
            pdf.drawString(left, y, "NO STAIRS PROVIDED")
        for stair in stairs:
            for line in [
                f"ID: {stair['id']} | LEVEL: {stair['level_id']} -> {stair['target_level_id']}",
                f"WIDTH: {stair['width']:.2f} FT | RISERS: {stair['riser_count']} | RISE: {stair['rise']}",
                f"RUN: {stair['run']} | TREADS: {stair['tread_count']} | CONNECTION: {stair['connection_id']}",
            ]:
                pdf.drawString(left, y, line)
                y -= 14
            pdf.setStrokeColor(colors.HexColor("#7c3aed"))
            pdf.setLineWidth(1.2)
            sx = left
            sy = y
            pdf.line(sx, sy, sx + min(width - 60, stair["riser_count"] * 8), sy)
            for step in range(min(stair["riser_count"], 40)):
                x = sx + step * 8
                pdf.line(x, sy, x, sy + 8)
            y -= 44
        pdf.showPage()

    @staticmethod
    def _pdf_schedule_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "DOOR AND WINDOW SCHEDULES", "A-DS", page_width, page_height, add_watermark
        )
        left, bottom, width, height = box
        ArchitecturalDrawingService._pdf_table(
            pdf,
            left,
            bottom + height - 20,
            ["SOURCE ID", "TYPE", "LEVEL", "HOST WALL", "OFFSET FT", "WIDTH FT", "HEIGHT FT", "SILL FT"],
            [
                [
                    item["id"],
                    item["type"],
                    item["level_name"],
                    item["wall_id"],
                    f"{item['offset']:.2f}",
                    f"{item['width']:.2f}",
                    f"{item['height']:.2f}",
                    f"{item['sill_height']:.2f}",
                ]
                for item in payload["schedules"]["doors"] + payload["schedules"]["windows"]
            ],
            [110, 70, 120, 110, 80, 80, 80, 70],
        )
        pdf.showPage()

    @staticmethod
    def _pdf_area_sheet(
        pdf: Any,
        payload: Dict[str, Any],
        page_width: float,
        page_height: float,
        add_watermark: bool,
    ) -> None:
        from reportlab.lib import colors

        box = ArchitecturalDrawingService._pdf_base(
            pdf, payload, "ROOM AND FLOOR AREA SCHEDULES", "A-AR", page_width, page_height, add_watermark
        )
        left, bottom, width, height = box
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(left, bottom + height - 10, f"TOTAL BUILDING AREA: {payload['schedules']['total_building_area_sqft']:.2f} SQFT")
        ArchitecturalDrawingService._pdf_table(
            pdf,
            left,
            bottom + height - 32,
            ["SOURCE ID", "ROOM", "LEVEL", "TYPE", "AREA SQFT", "PERIMETER FT"],
            [
                [
                    item["id"],
                    item["name"],
                    item["level_id"],
                    item["room_type"],
                    f"{item['area_sqft']:.2f}",
                    f"{item['perimeter_ft']:.2f}",
                ]
                for item in payload["schedules"]["rooms"]
            ],
            [110, 150, 110, 130, 100, 110],
        )
        y = bottom + 110
        pdf.setFillColor(colors.HexColor("#1e293b"))
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(left, y, "FLOOR AREA SUMMARY")
        pdf.setFont("Helvetica", 8)
        y -= 14
        for item in payload["schedules"]["floor_areas"]:
            pdf.drawString(
                left,
                y,
                f"{item['level_name']} | ELEV {item['elevation']:.2f} FT | {item['floor_area_sqft']:.2f} SQFT",
            )
            y -= 12
        pdf.showPage()

    @staticmethod
    def _pdf_table(
        pdf: Any,
        left: float,
        top: float,
        headers: Sequence[str],
        rows: Sequence[Sequence[Any]],
        widths: Sequence[float],
    ) -> None:
        from reportlab.lib import colors

        pdf.setFillColor(colors.HexColor("#e2e8f0"))
        pdf.setStrokeColor(colors.HexColor("#334155"))
        pdf.setLineWidth(0.6)
        x = left
        for header, column_width in zip(headers, widths):
            pdf.rect(x, top - 16, column_width, 16, fill=1, stroke=1)
            pdf.setFillColor(colors.HexColor("#0f172a"))
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawString(x + 3, top - 11, str(header))
            pdf.setFillColor(colors.HexColor("#e2e8f0"))
            x += column_width
        y = top - 16
        pdf.setFont("Helvetica", 6.5)
        for row in rows:
            if y < 110:
                break
            y -= 12
            x = left
            for value, column_width in zip(row, widths):
                pdf.setFillColor(colors.white)
                pdf.rect(x, y, column_width, 12, fill=1, stroke=0)
                pdf.setFillColor(colors.HexColor("#1e293b"))
                pdf.drawString(x + 3, y + 3, str(value)[:32])
                x += column_width

    @staticmethod
    def generate_dxf(
        cbm: CanonicalBuildingModel,
        add_watermark: bool = True,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        import ezdxf
        fixed_metadata = ezdxf.options.write_fixed_meta_data_for_testing
        ezdxf.options.write_fixed_meta_data_for_testing = True
        try:
            from ezdxf.enums import TextEntityAlignment

            _validate_cbm(cbm)
            payload = ArchitecturalDrawingService.generate_drawings_payload(cbm, project_metadata)
            document = ezdxf.new("R2010")
            document.header["$FINGERPRINTGUID"] = "{00000000-0000-0000-0000-000000000000}"
            document.header["$VERSIONGUID"] = "{00000000-0000-0000-0000-000000000000}"
            modelspace = document.modelspace()
            if XDATA_APP_ID not in document.appids:
                document.appids.new(XDATA_APP_ID)
            app_id = XDATA_APP_ID

            layers = [
                ("BOUNDARY", 6),
                ("SETBACKS", 5),
                ("EXTERNAL_WALLS", 1),
                ("INTERNAL_WALLS", 3),
                ("DOORS", 2),
                ("WINDOWS", 4),
                ("OTHER_OPENINGS", 6),
                ("ROOM_LABELS", 7),
                ("STAIRS", 5),
                ("SLABS", 2),
                ("ROOF", 6),
                ("DIMENSIONS", 1),
                ("SCHEDULE", 7),
                ("ELEVATION", 4),
                ("SECTION", 3),
            ]
            for level in payload["levels"]:
                layers.extend(
                    [
                        (f"L{level['index']:02d}_EXTERNAL_WALLS", 1),
                        (f"L{level['index']:02d}_INTERNAL_WALLS", 3),
                        (f"L{level['index']:02d}_DOORS", 2),
                        (f"L{level['index']:02d}_WINDOWS", 4),
                        (f"L{level['index']:02d}_STAIRS", 5),
                    ]
                )
            for name, color in layers:
                if name not in document.layers:
                    document.layers.new(name, dxfattribs={"color": color})

            def tag(entity: Any, values: Sequence[Any]) -> None:
                entity.set_xdata(app_id, [("1000", str(value)) for value in values])

            boundary = payload["site"]["boundary"]
            if boundary and boundary[0] != boundary[-1]:
                boundary = boundary + [boundary[0]]
            entity = modelspace.add_lwpolyline(boundary, dxfattribs={"layer": "BOUNDARY", "closed": True})
            tag(entity, ["site_boundary", payload["site"]["site_id"]])

            setbacks = payload["site"]["setbacks"]["polygon"]
            entity = modelspace.add_lwpolyline(setbacks + [setbacks[0]], dxfattribs={"layer": "SETBACKS", "closed": True})
            tag(entity, ["setbacks", payload["site"]["setbacks"]["source"]])

            wall_map = _wall_map(cbm)
            for level in payload["levels"]:
                index = level["index"]
                openings = [op for op in cbm.openings if op.level_id == level["level_id"]]
                for wall_data in level["walls"]:
                    wall = wall_map[wall_data["id"]]
                    base_layer = "EXTERNAL_WALLS" if wall.wall_type == "exterior" else "INTERNAL_WALLS"
                    layer = f"L{index:02d}_{base_layer}" if index > 0 else base_layer
                    for segment in wall_data["solid_segments"]:
                        line = modelspace.add_line(
                            (segment["start"][0], segment["start"][1]),
                            (segment["end"][0], segment["end"][1]),
                            dxfattribs={"layer": layer},
                        )
                        tag(line, ["wall", wall.id, wall.level_id, wall.wall_type, wall_data["shared_wall_id"]])
                    for opening in [op for op in openings if op.wall_id == wall.id]:
                        span = _opening_span(opening, wall)
                        opening_layer_name = {
                            "door": "DOORS",
                            "window": "WINDOWS",
                            "ventilator": "OTHER_OPENINGS",
                            "arch": "OTHER_OPENINGS",
                        }[opening.opening_type]
                        opening_layer = f"L{index:02d}_{opening_layer_name}" if index > 0 else opening_layer_name
                        line = modelspace.add_line(
                            (span["start"][0], span["start"][1]),
                            (span["end"][0], span["end"][1]),
                            dxfattribs={"layer": opening_layer},
                        )
                        tag(
                            line,
                            [
                                "opening",
                                opening.id,
                                opening.wall_id,
                                opening.level_id,
                                opening.opening_type,
                                _round(opening.offset_from_start),
                                _round(opening.width),
                                _round(opening.height),
                            ],
                        )
                        text = modelspace.add_text(
                            f"{opening.id} {opening.opening_type} {opening.width:.2f}x{opening.height:.2f}",
                            dxfattribs={"layer": opening_layer, "height": 0.45},
                        )
                        text.set_placement((span["start"][0], span["start"][1] + 0.6))
                        tag(text, ["opening_label", opening.id, opening.wall_id])

                for room_data in level["rooms"]:
                    text = modelspace.add_text(
                        f"{room_data['id']} {room_data['name']} {room_data['area_sqft']:.2f}sf",
                        dxfattribs={"layer": "ROOM_LABELS", "height": 0.4},
                    )
                    centroid_x = sum(point[0] for point in room_data["polygon"]) / len(room_data["polygon"])
                    centroid_y = sum(point[1] for point in room_data["polygon"]) / len(room_data["polygon"])
                    text.set_placement((centroid_x, centroid_y), align=TextEntityAlignment.MIDDLE_CENTER)
                    tag(text, ["room", room_data["id"], room_data["level_id"]])

                for stair_data in level["stairs"]:
                    layer = f"L{index:02d}_STAIRS" if index > 0 else "STAIRS"
                    line = modelspace.add_line(
                        (stair_data["start"][0], stair_data["start"][1]),
                        (stair_data["end"][0], stair_data["end"][1]),
                        dxfattribs={"layer": layer},
                    )
                    tag(line, ["stair", stair_data["id"], stair_data["level_id"]])

                for slab_data in level["slabs"]:
                    if len(slab_data["polygon"]) < 3:
                        continue
                    line = modelspace.add_lwpolyline(
                        slab_data["polygon"] + [slab_data["polygon"][0]],
                        dxfattribs={"layer": "SLABS", "closed": True},
                    )
                    tag(line, ["slab", slab_data["id"], slab_data["level_id"]])

            if cbm.roof:
                roof_points = cbm.roof.polygon
                if not roof_points:
                    xs = [point[0] for point in payload["site"]["boundary"]]
                    ys = [point[1] for point in payload["site"]["boundary"]]
                    overhang = float(cbm.roof.overhang or 0.0)
                    roof_points = [
                        (min(xs) - overhang, min(ys) - overhang),
                        (max(xs) + overhang, min(ys) - overhang),
                        (max(xs) + overhang, max(ys) + overhang),
                        (min(xs) - overhang, max(ys) + overhang),
                    ]
                roof = modelspace.add_lwpolyline(
                    roof_points + [roof_points[0]],
                    dxfattribs={"layer": "ROOF", "closed": True},
                )
                tag(roof, ["roof", cbm.roof.id, cbm.roof.roof_type])

            elevation_x = float(cbm.site.plot_width) + 20.0
            for level in payload["levels"]:
                line = modelspace.add_line(
                    (elevation_x, float(level["elevation"])),
                    (elevation_x + float(cbm.site.plot_width), float(level["elevation"])),
                    dxfattribs={"layer": "ELEVATION"},
                )
                tag(line, ["level_elevation", level["level_id"], _round(level["elevation"])])
                text = modelspace.add_text(
                    f"{level['name']} +{level['elevation']:.2f} FT",
                    dxfattribs={"layer": "ELEVATION", "height": 0.6},
                )
                text.set_placement((elevation_x, float(level["elevation"]) + 0.4))

            section_x = elevation_x
            for key in ["longitudinal_section_aa", "transverse_section_bb"]:
                section = payload["sections"][key]
                for level in section["levels"]:
                    line = modelspace.add_line(
                        (section_x, float(level["elevation"])),
                        (section_x + float(cbm.site.plot_length), float(level["elevation"])),
                        dxfattribs={"layer": "SECTION"},
                    )
                    tag(line, ["section_level", key, level["level_id"], _round(level["elevation"])])
                section_x += float(cbm.site.plot_length) + 30.0

            schedule_x = float(cbm.site.plot_width) + 20.0
            schedule_y = float(cbm.site.plot_length) + 20.0
            metadata_lines = [
                "NAKSHA AI - CANONICAL ARCHITECTURAL DRAWING",
                f"PROJECT: {payload['title']} | ID: {payload['project_id']}",
                f"SHEET SIZE: {payload['sheet_size']} | SCALE: {payload['drawing_scale']}",
                f"REVISION: {payload['revision']['revision']} | DATE: {payload['revision']['date']}",
                f"REVISION SOURCE: {payload['revision']['source']}",
                f"MODEL FINGERPRINT: {payload['fingerprint']}",
                f"DOORS: {len(payload['schedules']['doors'])} | WINDOWS: {len(payload['schedules']['windows'])}",
                f"TOTAL AREA: {payload['schedules']['total_building_area_sqft']:.2f} SQFT",
            ]
            if add_watermark:
                metadata_lines.append("NAKSHA AI VERIFIED CBM DXF")
            for line_text in metadata_lines:
                text = modelspace.add_text(line_text, dxfattribs={"layer": "SCHEDULE", "height": 0.7})
                text.set_placement((schedule_x, schedule_y))
                schedule_y -= 1.4

            north = modelspace.add_line(
                (float(cbm.site.plot_width) + 4.0, float(cbm.site.plot_length) - 8.0),
                (float(cbm.site.plot_width) + 4.0, float(cbm.site.plot_length)),
                dxfattribs={"layer": "DIMENSIONS"},
            )
            tag(north, ["north_arrow"])
            north_text = modelspace.add_text("N", dxfattribs={"layer": "DIMENSIONS", "height": 0.8})
            north_text.set_placement((float(cbm.site.plot_width) + 4.0, float(cbm.site.plot_length) + 0.5))

            buffer = io.StringIO()
            document.write(buffer)
            return buffer.getvalue().encode("utf-8")
        except ValueError:
            raise
        except Exception as exc:
            raise Exception(f"DXF generation failed: {str(exc)}")
        finally:
            ezdxf.options.write_fixed_meta_data_for_testing = fixed_metadata

    @staticmethod
    def generate_drawing_image(
        cbm: CanonicalBuildingModel,
        add_watermark: bool = True,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        from PIL import Image, ImageDraw, ImageFont

        payload = ArchitecturalDrawingService.generate_drawings_payload(cbm, project_metadata)
        width = int(11 * PNG_DPI)
        height = int(8.5 * PNG_DPI)
        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype("arial.ttf", 24)
            small_font = ImageFont.truetype("arial.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
            small_font = ImageFont.load_default()

        draw.text((60, 40), f"NAKSHA AI - {payload['title'].upper()}", fill="#0f172a", font=font)
        draw.text(
            (60, 76),
            f"CANONICAL DRAWING SET | SCALE {payload['drawing_scale']} | REV {payload['revision']['revision']} | DATE {payload['revision']['date']}",
            fill="#334155",
            font=small_font,
        )
        if add_watermark:
            draw.text((60, height - 48), "NAKSHA AI - VERIFIED CBM EXPORT", fill="#94a3b8", font=small_font)

        top = 130
        panel_width = (width - 180) // 2
        panel_height = (height - top - 100) // 2
        panels = [
            (60, top, "SITE AND SETBACKS", None),
            (60 + panel_width + 60, top, f"{payload['levels'][0]['name'].upper()} FLOOR PLAN", payload["levels"][0]),
            (60, top + panel_height + 40, "BUILDING ELEVATIONS", None),
            (60 + panel_width + 60, top + panel_height + 40, "SCHEDULE SUMMARY", None),
        ]
        for index, (x, y, title, level) in enumerate(panels):
            draw.rectangle((x, y, x + panel_width, y + panel_height), outline="#334155", width=2)
            draw.text((x + 12, y + 10), title, fill="#1e3a8a", font=small_font)
            if level:
                ArchitecturalDrawingService._png_draw_plan(
                    draw,
                    payload,
                    level,
                    (x + 20, y + 50, panel_width - 40, panel_height - 70),
                    small_font,
                )
            elif index == 0:
                ArchitecturalDrawingService._png_draw_plan(
                    draw,
                    payload,
                    None,
                    (x + 20, y + 50, panel_width - 40, panel_height - 70),
                    small_font,
                )
            elif index == 2:
                max_height = max(
                    [value["max_height_ft"] for value in payload["elevations"].values()] or [11.0]
                )
                for level_data in payload["levels"]:
                    line_y = y + panel_height - 70 - float(level_data["elevation"]) / max_height * (panel_height - 120)
                    draw.line((x + 30, line_y, x + panel_width - 30, line_y), fill="#334155", width=2)
                    draw.text(
                        (x + 34, line_y - 24),
                        f"{level_data['name']} +{level_data['elevation']:.2f} FT",
                        fill="#475569",
                        font=small_font,
                    )
            else:
                schedule_lines = [
                    f"DOORS: {len(payload['schedules']['doors'])}",
                    f"WINDOWS: {len(payload['schedules']['windows'])}",
                    f"ROOMS: {len(payload['schedules']['rooms'])}",
                    f"TOTAL AREA: {payload['schedules']['total_building_area_sqft']:.2f} SQFT",
                    f"LEVELS: {len(payload['levels'])}",
                    f"FINGERPRINT: {payload['fingerprint'][:20]}",
                ]
                for line_index, line_text in enumerate(schedule_lines):
                    draw.text((x + 24, y + 60 + line_index * 34), line_text, fill="#1e293b", font=small_font)

        buffer = io.BytesIO()
        image.save(buffer, format="PNG", dpi=(PNG_DPI, PNG_DPI), optimize=False)
        return buffer.getvalue()

    @staticmethod
    def _png_draw_plan(
        draw: Any,
        payload: Dict[str, Any],
        level: Optional[Dict[str, Any]],
        box: Tuple[int, int, int, int],
        font: Any,
    ) -> None:
        x, y, width, height = box
        boundary = payload["site"]["boundary"]
        xs = [point[0] for point in boundary]
        ys = [point[1] for point in boundary]
        scale = min(width / max(1.0, max(xs) - min(xs)), height / max(1.0, max(ys) - min(ys)))
        origin_x = x + (width - (max(xs) - min(xs)) * scale) / 2 - min(xs) * scale
        origin_y = y + (height - (max(ys) - min(ys)) * scale) / 2 + max(ys) * scale

        def point(value: Sequence[float]) -> Tuple[int, int]:
            return int(origin_x + float(value[0]) * scale), int(origin_y - float(value[1]) * scale)

        draw.line([point(value) for value in payload["site"]["boundary"]] + [point(payload["site"]["boundary"][0])], fill="#111827", width=3)
        setbacks = payload["site"]["setbacks"]["polygon"]
        draw.line([point(value) for value in setbacks] + [point(setbacks[0])], fill="#2563eb", width=2)
        if level:
            for room in level["rooms"]:
                if len(room["polygon"]) >= 3:
                    draw.line(
                        [point(value) for value in room["polygon"]] + [point(room["polygon"][0])],
                        fill="#93c5fd",
                        width=1,
                    )
            for wall in level["walls"]:
                for segment in wall["solid_segments"]:
                    draw.line(
                        [point(segment["start"]), point(segment["end"])],
                        fill="#111827" if wall["wall_type"] == "exterior" else "#475569",
                        width=3 if wall["wall_type"] == "exterior" else 2,
                    )
            for opening in level["openings"]:
                draw.line(
                    [point(opening["start"]), point(opening["end"])],
                    fill="#dc2626" if opening["type"] == "door" else "#0891b2",
                    width=4,
                )
        draw.text((x + 4, y + height - 24), "N", fill="#0f172a", font=font)
