import json
from hashlib import sha1
from typing import Any, Dict, List, Optional, Set, Tuple

from app.models.cbm_schemas import (
    CBM_SCHEMA_VERSION,
    SUPPORTED_CBM_VERSIONS,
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
from app.models.schemas import Door, FloorPlan, MaterialEstimate, Plot, Room, Window
from app.services.geometry_validator import CBMGeometryValidator

LEGACY_COMPATIBILITY_KEY = "legacy_compatibility"
WALL_DIRECTIONS = ("north", "south", "east", "west")


def _stable_id(prefix: str, *parts: Any) -> str:
    payload = json.dumps(list(parts), sort_keys=True, separators=(",", ":"), default=str)
    return f"{prefix}_{sha1(payload.encode('utf-8')).hexdigest()[:12]}"


def _level_id(index: int) -> str:
    return f"lvl_{int(index)}"


def _index_from_level_id(level_id: str, metadata: Optional[Dict[str, Any]] = None) -> int:
    if metadata and "floor_level" in metadata:
        return int(metadata["floor_level"])
    try:
        return int(str(level_id).rsplit("_", 1)[1])
    except (IndexError, ValueError):
        return 0


def _point(value: Tuple[float, float]) -> Tuple[float, float]:
    return (float(value[0]), float(value[1]))


def _wall_key(level_id: str, start: Tuple[float, float], end: Tuple[float, float]) -> Tuple[Any, ...]:
    p1, p2 = _point(start), _point(end)
    if p1 > p2:
        p1, p2 = p2, p1
    return (level_id, round(p1[0], 4), round(p1[1], 4), round(p2[0], 4), round(p2[1], 4))


def _edge_interval(room: Room, direction: str) -> Tuple[str, float, float, float]:
    x, y = float(room.x), float(room.y)
    width, length = float(room.width), float(room.length)
    if direction in ("north", "south"):
        return ("h", y if direction == "north" else y + length, x, x + width)
    return ("v", x + width if direction == "east" else x, y, y + length)


def _canonicalize_wall_records(
    records: Dict[Tuple[Any, ...], Dict[str, Any]], project_id: str
) -> List[Dict[str, Any]]:
    tolerance = 1e-4
    groups: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    for record in records.values():
        start, end = record["start"], record["end"]
        if abs(start[1] - end[1]) <= tolerance:
            orientation, line = "h", round(start[1], 4)
            axis_start, axis_end = sorted((start[0], end[0]))
        elif abs(start[0] - end[0]) <= tolerance:
            orientation, line = "v", round(start[0], 4)
            axis_start, axis_end = sorted((start[1], end[1]))
        else:
            orientation, line = "generic", None
            axis_start, axis_end = 0.0, 0.0
        key = (record["level_id"], orientation, line, axis_start, axis_end)
        group = groups.setdefault(
            (record["level_id"], orientation, line),
            {"intervals": [], "breakpoints": set()},
        )
        group["intervals"].append(
            {
                "start": axis_start,
                "end": axis_end,
                "wall_type": record["wall_type"],
                "room_ids": set(record["room_ids"]),
                "key": key,
            }
        )
        group["breakpoints"].update((axis_start, axis_end))

    canonical: List[Dict[str, Any]] = []
    for (level_id, orientation, line), group in sorted(groups.items(), key=lambda item: str(item[0])):
        intervals = group["intervals"]
        if orientation == "generic":
            points = [(interval["start"], interval["end"]) for interval in intervals]
        else:
            breakpoints = sorted(group["breakpoints"])
            points = list(zip(breakpoints, breakpoints[1:]))

        for axis_start, axis_end in points:
            if axis_end - axis_start <= tolerance:
                continue
            covering = [
                interval
                for interval in intervals
                if interval["start"] <= axis_start + tolerance and interval["end"] >= axis_end - tolerance
            ]
            if not covering:
                continue
            room_ids: Set[str] = set()
            wall_type = "interior"
            for interval in covering:
                room_ids.update(interval["room_ids"])
                if interval["wall_type"] in ("exterior", "boundary"):
                    wall_type = "exterior"
            if orientation == "h":
                start, end = (axis_start, line), (axis_end, line)
            elif orientation == "v":
                start, end = (line, axis_start), (line, axis_end)
            else:
                generic = covering[0]
                start, end = generic["key"][3], generic["key"][4]
                start, end = (float(start), float(line or 0.0)), (float(end), float(line or 0.0))
            canonical.append(
                {
                    "id": _stable_id("wall", project_id, level_id, orientation, line, axis_start, axis_end),
                    "level_id": level_id,
                    "start": start,
                    "end": end,
                    "wall_type": wall_type,
                    "room_ids": room_ids,
                    "orientation": orientation,
                    "line": line,
                    "axis_start": axis_start,
                    "axis_end": axis_end,
                }
            )
    return canonical


def _find_host_wall(
    canonical: List[Dict[str, Any]],
    level_id: str,
    room: Room,
    direction: str,
    position: float,
    width: float,
) -> Optional[str]:
    tolerance = 1e-3
    orientation, line, interval_start, interval_end = _edge_interval(room, direction)
    span_start = interval_start + float(position)
    span_end = span_start + float(width)
    candidates = [
        record
        for record in canonical
        if record["level_id"] == level_id
        and record["orientation"] == orientation
        and abs(float(record["line"] or 0.0) - line) <= tolerance
    ]
    exact = [
        record
        for record in candidates
        if record["axis_start"] <= span_start + tolerance and record["axis_end"] >= span_end - tolerance
    ]
    if exact:
        return min(exact, key=lambda record: record["axis_end"] - record["axis_start"])["id"]
    containing = [
        record
        for record in candidates
        if record["axis_start"] <= span_start + tolerance and record["axis_end"] >= span_start - tolerance
    ]
    if containing:
        return min(containing, key=lambda record: record["axis_end"] - record["axis_start"])["id"]
    return candidates[0]["id"] if candidates else None


def _rect_polygon(width: float, length: float) -> List[Tuple[float, float]]:
    return [
        (0.0, 0.0),
        (float(width), 0.0),
        (float(width), float(length)),
        (0.0, float(length)),
    ]


def _room_edge_points(room: Room, direction: str) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    x, y = float(room.x), float(room.y)
    width, length = float(room.width), float(room.length)
    if direction == "north":
        return ((x, y), (x + width, y))
    if direction == "south":
        return ((x, y + length), (x + width, y + length))
    if direction == "east":
        return ((x + width, y), (x + width, y + length))
    return ((x, y), (x, y + length))


def _is_axis_aligned_rectangle(polygon: List[Tuple[float, float]]) -> bool:
    if len(polygon) != 4:
        return False
    points = {(round(float(p[0]), 4), round(float(p[1]), 4)) for p in polygon}
    if len(points) != 4:
        return False
    xs = sorted({p[0] for p in points})
    ys = sorted({p[1] for p in points})
    if len(xs) != 2 or len(ys) != 2:
        return False
    return points == {(xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1])}


def _infer_wall_direction(wall: WallSegment, room: Room) -> Optional[str]:
    tolerance = 1e-3
    start, end = wall.start, wall.end
    for direction in WALL_DIRECTIONS:
        expected_start, expected_end = _room_edge_points(room, direction)
        forward = all(
            abs(actual - expected) <= tolerance
            for actual, expected in zip(start + end, expected_start + expected_end)
        )
        reverse = all(
            abs(actual - expected) <= tolerance
            for actual, expected in zip(start + end, expected_end + expected_start)
        )
        if forward or reverse:
            return direction
    return None


def _duplicates(values: List[str]) -> List[str]:
    seen: Set[str] = set()
    duplicates: Set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return sorted(duplicates)


class CBMAdapter:
    @staticmethod
    def to_cbm(plan: FloorPlan) -> CanonicalBuildingModel:
        warnings: List[str] = list(plan.warnings or [])
        legacy_snapshot = plan.model_dump(mode="json")
        plot = plan.plot
        site_boundary = _rect_polygon(plot.width, plot.length)

        max_floor = max([int(getattr(room, "floor_level", 0) or 0) for room in plan.rooms] or [0])
        levels: List[BuildingLevel] = []
        for index in range(max_floor + 1):
            levels.append(
                BuildingLevel(
                    level_id=_level_id(index),
                    index=index,
                    name="Ground Floor" if index == 0 else f"Floor {index + 1}",
                    elevation=float(index * 12.0),
                    height=11.0,
                    slab_thickness=0.75,
                    metadata={"legacy_floor_level": index},
                )
            )
        level_heights = {level.level_id: level.height for level in levels}
        level_elevations = {level.level_id: level.elevation for level in levels}

        site = SiteGeometry(
            site_id=_stable_id("site", plan.id),
            plot_width=plot.width,
            plot_length=plot.length,
            unit=plot.unit,
            marla_size=plot.marla_size,
            total_area_sqft=plot.total_area_sqft,
            boundary=site_boundary,
            metadata={"project_id": plan.id},
        )

        room_polygons: List[RoomPolygon] = []
        rooms_by_id: Dict[str, Room] = {}
        rooms_by_name: Dict[str, Room] = {}
        for room in plan.rooms:
            index = int(getattr(room, "floor_level", 0) or 0)
            level = _level_id(index)
            x, y = float(room.x), float(room.y)
            width, length = float(room.width), float(room.length)
            polygon = [
                (x, y),
                (x + width, y),
                (x + width, y + length),
                (x, y + length),
            ]
            room_polygons.append(
                RoomPolygon(
                    id=room.id,
                    level_id=level,
                    name=room.name,
                    room_type=room.type,
                    polygon=polygon,
                    area_sqft=room.sqft if room.sqft is not None else round(width * length, 1),
                    dimensions={"width": width, "length": length},
                    color=room.color,
                    ceiling_height=11.0,
                    furniture=[item.model_dump(mode="json") for item in room.furniture],
                    metadata={"legacy_floor_level": index, "legacy_room_id": room.id},
                )
            )
            rooms_by_id[room.id] = room
            rooms_by_name[room.name] = room

        wall_records: Dict[Tuple[Any, ...], Dict[str, Any]] = {}

        def add_wall(
            level_id: str,
            start: Tuple[float, float],
            end: Tuple[float, float],
            wall_type: str,
            room_id: Optional[str] = None,
        ) -> str:
            key = _wall_key(level_id, start, end)
            if key not in wall_records:
                p1, p2 = _point(start), _point(end)
                if p1 > p2:
                    p1, p2 = p2, p1
                wall_records[key] = {
                    "id": _stable_id("wall", plan.id, level_id, p1, p2),
                    "level_id": level_id,
                    "start": p1,
                    "end": p2,
                    "wall_type": wall_type,
                    "room_ids": set(),
                }
            record = wall_records[key]
            if wall_type in ("exterior", "boundary") and record["wall_type"] not in ("exterior", "boundary"):
                record["wall_type"] = wall_type
            if room_id:
                record["room_ids"].add(room_id)
            return record["id"]

        for level in levels:
            add_wall(level.level_id, (0.0, 0.0), (plot.width, 0.0), "exterior")
            add_wall(level.level_id, (plot.width, 0.0), (plot.width, plot.length), "exterior")
            add_wall(level.level_id, (plot.width, plot.length), (0.0, plot.length), "exterior")
            add_wall(level.level_id, (0.0, plot.length), (0.0, 0.0), "exterior")

        for room in plan.rooms:
            index = int(getattr(room, "floor_level", 0) or 0)
            level = _level_id(index)
            for direction in WALL_DIRECTIONS:
                start, end = _room_edge_points(room, direction)
                add_wall(level, start, end, "interior", room.id)

        canonical_walls = _canonicalize_wall_records(wall_records, plan.id)

        openings: List[Opening] = []
        for door in plan.doors:
            room = rooms_by_id.get(door.room_name) or rooms_by_name.get(door.room_name)
            if room is None:
                warnings.append(
                    f"Door '{door.id}' could not be mapped to a room and was not represented in CBM."
                )
                continue
            index = int(getattr(room, "floor_level", 0) or 0)
            level = _level_id(index)
            wall_id = _find_host_wall(canonical_walls, level, room, door.wall, door.position, door.width)
            if wall_id is None:
                warnings.append(f"Door '{door.id}' has no valid host wall and was not represented in CBM.")
                continue
            openings.append(
                Opening(
                    id=door.id,
                    wall_id=wall_id,
                    level_id=level,
                    opening_type="door",
                    offset_from_start=door.position,
                    width=door.width,
                    height=7.0,
                    sill_height=0.0,
                    swing=door.swing,
                    metadata={
                        "legacy": {
                            "room_name": door.room_name,
                            "wall": door.wall,
                            "position": door.position,
                            "width": door.width,
                            "swing": door.swing,
                            "opening_kind": "door",
                        }
                    },
                )
            )

        for window in plan.windows:
            room = rooms_by_id.get(window.room_name) or rooms_by_name.get(window.room_name)
            if room is None:
                warnings.append(
                    f"Window '{window.id}' could not be mapped to a room and was not represented in CBM."
                )
                continue
            index = int(getattr(room, "floor_level", 0) or 0)
            level = _level_id(index)
            wall_id = _find_host_wall(canonical_walls, level, room, window.wall, window.position, window.width)
            if wall_id is None:
                warnings.append(f"Window '{window.id}' has no valid host wall and was not represented in CBM.")
                continue
            openings.append(
                Opening(
                    id=window.id,
                    wall_id=wall_id,
                    level_id=level,
                    opening_type="window",
                    offset_from_start=window.position,
                    width=window.width,
                    height=4.0,
                    sill_height=3.0,
                    metadata={
                        "legacy": {
                            "room_name": window.room_name,
                            "wall": window.wall,
                            "position": window.position,
                            "width": window.width,
                            "opening_kind": "window",
                        }
                    },
                )
            )

        material_names = {"brick_masonry", "reinforced_concrete", "gypsum_board"}
        materials = [
            MaterialReference(
                material_id=_stable_id("material", name),
                name=name,
                category="concrete" if "concrete" in name else "finish" if "gypsum" in name else "masonry",
                unit="sqft",
            )
            for name in sorted(material_names)
        ]
        material_ids = {material.name: material.material_id for material in materials}

        walls: List[WallSegment] = []
        for record in sorted(canonical_walls, key=lambda item: item["id"]):
            level_id = record["level_id"]
            room_ids = sorted(record["room_ids"])
            owner = room_ids[0] if room_ids else None
            shared = room_ids[1:] if len(room_ids) > 1 else []
            walls.append(
                WallSegment(
                    id=record["id"],
                    level_id=level_id,
                    start=record["start"],
                    end=record["end"],
                    thickness=0.75,
                    height=level_heights.get(level_id, 11.0),
                    wall_type=record["wall_type"],
                    material="brick_masonry",
                    material_id=material_ids["brick_masonry"],
                    owner_room_id=owner,
                    shared_with_room_ids=shared,
                    shared_wall_id=record["id"] if shared else None,
                    is_shared=bool(shared),
                    metadata={
                        "orientation": record["orientation"],
                        "line": record["line"],
                        "axis_start": record["axis_start"],
                        "axis_end": record["axis_end"],
                    },
                )
            )

        slabs: List[FloorSlab] = []
        ceilings: List[CeilingPanel] = []
        for level in levels:
            slabs.append(
                FloorSlab(
                    id=_stable_id("slab", plan.id, level.level_id),
                    level_id=level.level_id,
                    polygon=site_boundary,
                    thickness=level.slab_thickness,
                    material="reinforced_concrete",
                    material_id=material_ids["reinforced_concrete"],
                    metadata={"elevation": level.elevation},
                )
            )
            ceilings.append(
                CeilingPanel(
                    id=_stable_id("ceiling", plan.id, level.level_id),
                    level_id=level.level_id,
                    polygon=site_boundary,
                    thickness=0.5,
                    material="gypsum_board",
                    material_id=material_ids["gypsum_board"],
                    metadata={"elevation": level.elevation + level.height},
                )
            )

        stairs: List[StairFlight] = []
        for room in plan.rooms:
            is_stair = "stair" in str(room.type).lower() or "stair" in str(room.name).lower()
            if not is_stair:
                continue
            index = int(getattr(room, "floor_level", 0) or 0)
            if index + 1 >= len(levels):
                continue
            level = _level_id(index)
            target = _level_id(index + 1)
            stairs.append(
                StairFlight(
                    id=_stable_id("stair", plan.id, room.id),
                    level_id=level,
                    target_level_id=target,
                    start_point=(float(room.x), float(room.y)),
                    end_point=(float(room.x + room.width), float(room.y + room.length)),
                    width=float(room.width),
                    riser_count=max(1, int(round(level_heights.get(level, 11.0) / 0.6))),
                    rise=level_heights.get(level, 11.0),
                    run=float(room.length),
                    tread_count=max(1, int(round(level_heights.get(level, 11.0) / 0.6)) - 1),
                    connected_level_ids=[level, target],
                    connection_id=_stable_id("stair_connection", plan.id, room.id),
                    metadata={"legacy_room_id": room.id},
                )
            )

        top_level = levels[-1]
        roof = RoofStructure(
            id=_stable_id("roof", plan.id),
            roof_type="flat_parapet",
            overhang=1.0,
            pitch_angle=0.0,
            elevation=top_level.elevation + top_level.height,
            polygon=site_boundary,
            dimensions={"width": float(plot.width), "length": float(plot.length)},
            material="reinforced_concrete",
            material_id=material_ids["reinforced_concrete"],
            metadata={"top_level_id": top_level.level_id},
        )

        return CanonicalBuildingModel(
            schema_version=CBM_SCHEMA_VERSION,
            project_id=plan.id,
            title=plan.title,
            description=plan.description,
            site=site,
            levels=levels,
            walls=walls,
            rooms=room_polygons,
            openings=openings,
            slabs=slabs,
            ceilings=ceilings,
            stairs=stairs,
            roof=roof,
            materials=materials,
            material_estimate=plan.material_estimate.model_dump(mode="json") if plan.material_estimate else None,
            metadata={
                "warnings": warnings,
                LEGACY_COMPATIBILITY_KEY: legacy_snapshot,
                "level_elevations": level_elevations,
            },
        )

    @staticmethod
    def from_cbm(cbm: CanonicalBuildingModel) -> FloorPlan:
        warnings: List[str] = list(cbm.metadata.get("warnings") or [])
        legacy_snapshot: Dict[str, Any] = cbm.metadata.get(LEGACY_COMPATIBILITY_KEY, {})
        plot = Plot(
            width=cbm.site.plot_width,
            length=cbm.site.plot_length,
            unit=cbm.site.unit,
            marla_size=cbm.site.marla_size,
            total_area_sqft=cbm.site.total_area_sqft,
        )

        rooms: List[Room] = []
        rooms_by_id: Dict[str, Room] = {}
        for polygon_room in cbm.rooms:
            if not _is_axis_aligned_rectangle(polygon_room.polygon):
                warnings.append(
                    f"Room '{polygon_room.id}' has an irregular polygon; legacy output uses its bounding rectangle."
                )
            xs = [float(point[0]) for point in polygon_room.polygon]
            ys = [float(point[1]) for point in polygon_room.polygon]
            x, y = min(xs), min(ys)
            width, length = max(xs) - x, max(ys) - y
            index = _index_from_level_id(polygon_room.level_id, polygon_room.metadata)
            try:
                room = Room(
                    id=polygon_room.id,
                    name=polygon_room.name,
                    type=polygon_room.room_type,
                    x=x,
                    y=y,
                    width=width,
                    length=length,
                    sqft=polygon_room.area_sqft,
                    color=polygon_room.color,
                    furniture=polygon_room.furniture,
                    floor_level=index,
                )
            except Exception as exc:
                warnings.append(
                    f"Room '{polygon_room.id}' cannot be represented in the legacy schema ({exc}); omitted."
                )
                continue
            rooms.append(room)
            rooms_by_id[room.id] = room

        walls_by_id = {wall.id: wall for wall in cbm.walls}
        doors: List[Door] = []
        windows: List[Window] = []
        for opening in cbm.openings:
            wall = walls_by_id.get(opening.wall_id)
            if wall is None:
                warnings.append(
                    f"Opening '{opening.id}' references unknown wall '{opening.wall_id}' and was omitted."
                )
                continue
            legacy = opening.metadata.get("legacy", {})
            room = None
            legacy_room_name = legacy.get("room_name")
            if legacy_room_name:
                room = next(
                    (candidate for candidate in rooms if candidate.id == legacy_room_name or candidate.name == legacy_room_name),
                    None,
                )
            if room is None and wall.owner_room_id:
                room = rooms_by_id.get(wall.owner_room_id)
            if room is None:
                for room_id in wall.shared_with_room_ids:
                    if room_id in rooms_by_id:
                        room = rooms_by_id[room_id]
                        break
            if room is None:
                warnings.append(
                    f"Opening '{opening.id}' has no resolvable legacy host room and was omitted."
                )
                continue

            room_name = legacy.get("room_name", room.name)
            direction = legacy.get("wall") or _infer_wall_direction(wall, room)
            if direction not in WALL_DIRECTIONS:
                warnings.append(
                    f"Opening '{opening.id}' has no representable legacy wall direction and was omitted."
                )
                continue

            position = float(legacy.get("position", opening.offset_from_start))
            width = float(legacy.get("width", opening.width))
            if opening.opening_type == "door":
                swing = legacy.get("swing", opening.swing or "inward_left")
                if swing not in ("inward_left", "inward_right", "outward"):
                    warnings.append(
                        f"Door '{opening.id}' uses unsupported swing '{swing}'; legacy swing reset to inward_left."
                    )
                    swing = "inward_left"
                doors.append(
                    Door(
                        id=opening.id,
                        room_name=room_name,
                        wall=direction,
                        position=position,
                        width=width,
                        swing=swing,
                    )
                )
            elif opening.opening_type == "window":
                windows.append(
                    Window(
                        id=opening.id,
                        room_name=room_name,
                        wall=direction,
                        position=position,
                        width=width,
                    )
                )
            else:
                warnings.append(
                    f"Opening '{opening.id}' type '{opening.opening_type}' has no legacy equivalent and was omitted."
                )

        material_estimate = None
        if cbm.material_estimate:
            try:
                material_estimate = MaterialEstimate(**cbm.material_estimate)
            except Exception as exc:
                warnings.append(f"Material estimate could not be restored ({exc}).")

        restored = {
            key: legacy_snapshot[key]
            for key in ("bylaws_report", "vastu_report", "impact_summary", "version", "disclaimer")
            if key in legacy_snapshot
        }
        return FloorPlan(
            id=cbm.project_id,
            title=cbm.title,
            description=cbm.description,
            plot=plot,
            rooms=rooms,
            doors=doors,
            windows=windows,
            material_estimate=material_estimate,
            warnings=warnings,
            **restored,
        )

    @staticmethod
    def validate_cbm(cbm: CanonicalBuildingModel) -> List[str]:
        errors: List[str] = []
        if cbm.schema_version not in SUPPORTED_CBM_VERSIONS:
            errors.append(
                f"Unsupported CBM schema version '{cbm.schema_version}'. Supported: {', '.join(SUPPORTED_CBM_VERSIONS)}."
            )

        scope_ids = {
            "level": [level.level_id for level in cbm.levels],
            "wall": [wall.id for wall in cbm.walls],
            "room": [room.id for room in cbm.rooms],
            "opening": [opening.id for opening in cbm.openings],
            "slab": [slab.id for slab in cbm.slabs],
            "ceiling": [ceiling.id for ceiling in cbm.ceilings],
            "stair": [stair.id for stair in cbm.stairs],
            "material": [material.material_id for material in cbm.materials],
        }
        if cbm.roof:
            scope_ids["roof"] = [cbm.roof.id]
        for scope, values in scope_ids.items():
            for duplicate in _duplicates(values):
                errors.append(f"Duplicate {scope} identifier '{duplicate}'.")

        level_ids = set(scope_ids["level"])
        wall_ids = set(scope_ids["wall"])
        room_ids = set(scope_ids["room"])
        material_ids = set(scope_ids["material"])

        for level in cbm.levels:
            if level.elevation < 0:
                errors.append(f"Level '{level.level_id}' has a negative elevation.")

        for wall in cbm.walls:
            if wall.level_id not in level_ids:
                errors.append(f"Wall '{wall.id}' references non-existent level ID '{wall.level_id}'.")
            if wall.start == wall.end:
                errors.append(f"Wall '{wall.id}' has zero length.")
            if wall.material_id and material_ids and wall.material_id not in material_ids:
                errors.append(f"Wall '{wall.id}' references non-existent material ID '{wall.material_id}'.")
            if wall.owner_room_id and wall.owner_room_id not in room_ids:
                errors.append(f"Wall '{wall.id}' owner room '{wall.owner_room_id}' does not exist.")
            for room_id in wall.shared_with_room_ids:
                if room_id not in room_ids:
                    errors.append(f"Wall '{wall.id}' shared room '{room_id}' does not exist.")
            if wall.shared_wall_id and wall.shared_wall_id != wall.id:
                errors.append(f"Wall '{wall.id}' has mismatched shared wall ID '{wall.shared_wall_id}'.")
            if wall.is_shared != bool(wall.shared_with_room_ids):
                errors.append(f"Wall '{wall.id}' shared flag does not match its shared room relationships.")

        for room in cbm.rooms:
            if room.level_id not in level_ids:
                errors.append(f"Room '{room.id}' references non-existent level ID '{room.level_id}'.")
            valid, message, _ = CBMGeometryValidator.validate_polygon_geometry(room.polygon)
            if not valid:
                errors.append(f"Room '{room.id}' has invalid geometry: {message}")

        for opening in cbm.openings:
            if opening.level_id not in level_ids:
                errors.append(f"Opening '{opening.id}' references non-existent level ID '{opening.level_id}'.")
            wall = next((candidate for candidate in cbm.walls if candidate.id == opening.wall_id), None)
            if wall is None:
                errors.append(f"Opening '{opening.id}' references non-existent wall ID '{opening.wall_id}'.")
            elif wall.level_id != opening.level_id:
                errors.append(
                    f"Opening '{opening.id}' level '{opening.level_id}' does not match host wall level '{wall.level_id}'."
                )

        errors.extend(CBMGeometryValidator.validate_openings(cbm.openings, cbm.walls, cbm.levels))

        for slab in cbm.slabs:
            if slab.level_id not in level_ids:
                errors.append(f"Slab '{slab.id}' references non-existent level ID '{slab.level_id}'.")
            valid, message, _ = CBMGeometryValidator.validate_polygon_geometry(slab.polygon)
            if not valid:
                errors.append(f"Slab '{slab.id}' has invalid geometry: {message}")
            if slab.material_id and material_ids and slab.material_id not in material_ids:
                errors.append(f"Slab '{slab.id}' references non-existent material ID '{slab.material_id}'.")

        for ceiling in cbm.ceilings:
            if ceiling.level_id not in level_ids:
                errors.append(f"Ceiling '{ceiling.id}' references non-existent level ID '{ceiling.level_id}'.")
            valid, message, _ = CBMGeometryValidator.validate_polygon_geometry(ceiling.polygon)
            if not valid:
                errors.append(f"Ceiling '{ceiling.id}' has invalid geometry: {message}")
            if ceiling.material_id and material_ids and ceiling.material_id not in material_ids:
                errors.append(f"Ceiling '{ceiling.id}' references non-existent material ID '{ceiling.material_id}'.")

        for stair in cbm.stairs:
            if stair.level_id not in level_ids:
                errors.append(f"Stair '{stair.id}' references non-existent start level ID '{stair.level_id}'.")
            if stair.target_level_id not in level_ids:
                errors.append(f"Stair '{stair.id}' references non-existent target level ID '{stair.target_level_id}'.")
            if stair.level_id == stair.target_level_id:
                errors.append(f"Stair '{stair.id}' must connect two distinct levels.")
            for level_id in stair.connected_level_ids:
                if level_id not in level_ids:
                    errors.append(f"Stair '{stair.id}' references non-existent connected level ID '{level_id}'.")

        if cbm.roof and cbm.roof.material_id and material_ids and cbm.roof.material_id not in material_ids:
            errors.append(f"Roof '{cbm.roof.id}' references non-existent material ID '{cbm.roof.material_id}'.")

        errors.extend(CBMGeometryValidator.validate_site_setbacks(cbm.site, cbm.rooms))
        errors.extend(CBMGeometryValidator.detect_room_overlaps(cbm.rooms))
        return errors

    @staticmethod
    def serialize(cbm: CanonicalBuildingModel) -> Dict[str, Any]:
        return cbm.model_dump(mode="json")

    @staticmethod
    def deserialize(payload: Any, validate: bool = True) -> CanonicalBuildingModel:
        if isinstance(payload, CanonicalBuildingModel):
            cbm = payload
        elif isinstance(payload, dict):
            version = payload.get("schema_version", CBM_SCHEMA_VERSION)
            if version not in SUPPORTED_CBM_VERSIONS:
                raise ValueError(
                    f"Unsupported CBM schema version '{version}'. Supported versions: {', '.join(SUPPORTED_CBM_VERSIONS)}"
                )
            try:
                cbm = CanonicalBuildingModel(**payload)
            except Exception as exc:
                raise ValueError(f"Malformed CBM payload: {exc}") from exc
        else:
            raise ValueError("CBM payload must be an object.")

        if validate:
            errors = CBMAdapter.validate_cbm(cbm)
            if errors:
                raise ValueError("Invalid CBM payload: " + "; ".join(errors))
        return cbm
