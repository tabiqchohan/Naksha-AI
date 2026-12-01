from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field
from shapely.geometry import Polygon, box

from app.bylaws_config import DEFAULT_SETBACKS
from app.models.cbm_schemas import CanonicalBuildingModel, RoomPolygon, WallSegment
from app.services.cbm_adapter import CBMAdapter
from app.services.constraint_engine import RoomConstraint, SiteConstraints, Zone
from app.services.geometry_validator import CBMGeometryValidator, CBMValidationPipeline

TOLERANCE = 1e-3


class ArchitecturalValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    score: float = 100.0
    details: Dict[str, Any] = Field(default_factory=dict)


def _room_bounds(room: RoomPolygon) -> Tuple[float, float, float, float, float, float]:
    xs = [float(point[0]) for point in room.polygon]
    ys = [float(point[1]) for point in room.polygon]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    return min_x, min_y, max_x, max_y, max_x - min_x, max_y - min_y


def _shared_bounds(
    first: Tuple[float, float, float, float, float, float],
    second: Tuple[float, float, float, float, float, float],
) -> Optional[Tuple[str, float, float, float]]:
    f_min_x, f_min_y, f_max_x, f_max_y, _, _ = first
    s_min_x, s_min_y, s_max_x, s_max_y, _, _ = second
    vertical = None
    if abs(f_max_x - s_min_x) <= TOLERANCE or abs(s_max_x - f_min_x) <= TOLERANCE:
        overlap = min(f_max_y, s_max_y) - max(f_min_y, s_min_y)
        if overlap > TOLERANCE:
            vertical = (f_max_x if abs(f_max_x - s_min_x) <= TOLERANCE else f_min_x, max(f_min_y, s_min_y), min(f_max_y, s_max_y), overlap)
    horizontal = None
    if abs(f_max_y - s_min_y) <= TOLERANCE or abs(s_max_y - f_min_y) <= TOLERANCE:
        overlap = min(f_max_x, s_max_x) - max(f_min_x, s_min_x)
        if overlap > TOLERANCE:
            horizontal = (f_max_y if abs(f_max_y - s_min_y) <= TOLERANCE else f_min_y, max(f_min_x, s_min_x), min(f_max_x, s_max_x), overlap)
    if vertical and horizontal:
        return max((vertical, horizontal), key=lambda value: value[3])
    return vertical or horizontal


class ArchitecturalGeometryValidator:
    @staticmethod
    def buildable_bounds(cbm: CanonicalBuildingModel) -> Tuple[float, float, float, float]:
        setbacks = cbm.site.setbacks or {}
        front = float(setbacks.get("front", DEFAULT_SETBACKS["front"]))
        rear = float(setbacks.get("rear", DEFAULT_SETBACKS["rear"]))
        left = float(setbacks.get("left", DEFAULT_SETBACKS["left"]))
        right = float(setbacks.get("right", DEFAULT_SETBACKS["right"]))
        min_x, min_y = left, front
        max_x, max_y = cbm.site.plot_width - right, cbm.site.plot_length - rear
        return float(min_x), float(min_y), float(max_x), float(max_y)

    @staticmethod
    def _wall_covers(wall: WallSegment, line: float, start: float, end: float, orientation: str) -> bool:
        if orientation == "horizontal":
            if abs(wall.start[1] - wall.end[1]) > TOLERANCE:
                return False
            if abs(wall.start[1] - line) > TOLERANCE:
                return False
            wall_start, wall_end = sorted((float(wall.start[0]), float(wall.end[0])))
        else:
            if abs(wall.start[0] - wall.end[0]) > TOLERANCE:
                return False
            if abs(wall.start[0] - line) > TOLERANCE:
                return False
            wall_start, wall_end = sorted((float(wall.start[1]), float(wall.end[1])))
        overlap = min(end, wall_end) - max(start, wall_start)
        return overlap >= TOLERANCE

    @staticmethod
    def _validate_walls(cbm: CanonicalBuildingModel, errors: List[str]) -> None:
        walls_by_level: Dict[str, List[WallSegment]] = {}
        for wall in cbm.walls:
            walls_by_level.setdefault(wall.level_id, []).append(wall)

        deduplicated = CBMGeometryValidator.deduplicate_walls(cbm.walls)
        if len(deduplicated) != len(cbm.walls):
            errors.append("Duplicate wall segments detected in canonical model")

        for room in cbm.rooms:
            min_x, min_y, max_x, max_y, _, _ = _room_bounds(room)
            edges = [
                ("north", min_y, min_x, max_x, "horizontal"),
                ("south", max_y, min_x, max_x, "horizontal"),
                ("west", min_x, min_y, max_y, "vertical"),
                ("east", max_x, min_y, max_y, "vertical"),
            ]
            level_walls = walls_by_level.get(room.level_id, [])
            for edge_name, line, start, end, orientation in edges:
                if not any(
                    ArchitecturalGeometryValidator._wall_covers(wall, line, start, end, orientation)
                    for wall in level_walls
                ):
                    errors.append(
                        f"Room '{room.name}' ({room.id}) has no canonical wall on its {edge_name} edge"
                    )

        for index, first in enumerate(cbm.rooms):
            for second in cbm.rooms[index + 1 :]:
                if first.level_id != second.level_id:
                    continue
                shared = _shared_bounds(_room_bounds(first), _room_bounds(second))
                if shared is None:
                    continue
                line, start, end, _ = shared
                orientation = "horizontal" if line in {_room_bounds(first)[1], _room_bounds(first)[3]} else "vertical"
                candidates = [
                    wall
                    for wall in walls_by_level.get(first.level_id, [])
                    if ArchitecturalGeometryValidator._wall_covers(wall, line, start, end, orientation)
                ]
                if not candidates:
                    errors.append(
                        f"Shared wall between '{first.name}' and '{second.name}' is missing"
                    )
                    continue
                members = {first.id, second.id}
                consistent = any(
                    members.issubset({wall.owner_room_id} | set(wall.shared_with_room_ids)) and wall.is_shared
                    for wall in candidates
                )
                if not consistent:
                    errors.append(
                        f"Shared wall between '{first.name}' and '{second.name}' has inconsistent ownership"
                    )

    @staticmethod
    def _validate_stairs(cbm: CanonicalBuildingModel, errors: List[str], details: Dict[str, Any]) -> None:
        levels = sorted(cbm.levels, key=lambda level: level.index)
        stair_rooms = [
            room for room in cbm.rooms if room.room_type == "staircase" or "stair" in room.name.lower()
        ]
        details["stair_room_count"] = len(stair_rooms)
        details["stair_connection_count"] = len(cbm.stairs)
        if len(levels) < 2:
            return
        if not stair_rooms:
            errors.append("Multi-storey model has no staircase room")
        for index in range(len(levels) - 1):
            source = levels[index].level_id
            target = levels[index + 1].level_id
            if not any(stair.level_id == source and stair.target_level_id == target for stair in cbm.stairs):
                errors.append(f"No stair flight connects level '{source}' to level '{target}'")
        stair_by_level: Dict[str, List[RoomPolygon]] = {}
        for room in stair_rooms:
            stair_by_level.setdefault(room.level_id, []).append(room)
        reference: Optional[Tuple[float, float, float, float]] = None
        for level in levels:
            candidates = stair_by_level.get(level.level_id, [])
            if not candidates:
                errors.append(f"Stair alignment failed: level '{level.level_id}' has no stair footprint")
                continue
            bounds = _room_bounds(candidates[0])
            current = (bounds[0], bounds[1], bounds[2], bounds[3])
            if reference is None:
                reference = current
            elif any(abs(a - b) > 0.05 for a, b in zip(reference, current)):
                errors.append(
                    f"Floor alignment failed: stair footprint on level '{level.level_id}' does not match the ground floor"
                )

    @staticmethod
    def _validate_architectural_constraints(
        cbm: CanonicalBuildingModel,
        spec_by_key: Dict[str, RoomConstraint],
        warnings: List[str],
        details: Dict[str, Any],
    ) -> None:
        room_polygons: Dict[str, Polygon] = {}
        room_by_id: Dict[str, Any] = {}
        corridor_polygons: Dict[str, List[Polygon]] = {}
        wet_polygons: List[Polygon] = []
        for room in cbm.rooms:
            poly = Polygon(room.polygon)
            room_polygons[room.id] = poly
            room_by_id[room.id] = room
            if room.room_type == "corridor":
                corridor_polygons.setdefault(room.level_id, []).append(poly)
            if room.room_type in {"attached_bath", "powder_room", "kitchen", "dirty_kitchen"}:
                wet_polygons.append(poly)

        spec_level_counts: Dict[str, int] = {}
        for spec in spec_by_key.values():
            spec_level_counts[spec.level_id] = spec_level_counts.get(spec.level_id, 0) + 1
        for level_id, expected_count in spec_level_counts.items():
            if expected_count >= 4 and not corridor_polygons.get(level_id):
                warnings.append(f"Circulation check: level '{level_id}' has no corridor room")

        for room_id, poly in room_polygons.items():
            spec = spec_by_key.get(room_id)
            if spec is None:
                continue
            corridors = corridor_polygons.get(spec.level_id, [])
            if corridors and room_by_id[room_id].room_type != "corridor" and min(poly.distance(item) for item in corridors) > 18.0:
                warnings.append(f"Circulation check: room '{room.name}' is too far from a corridor")
            for required in spec.required_adjacent:
                target = room_polygons.get(required)
                if target is not None and poly.distance(target) > 10.0:
                    warnings.append(f"Adjacency constraint: room '{room.name}' is not near '{required}'")
            if spec.zone == Zone.PRIVATE:
                for other_id, other_poly in room_polygons.items():
                    other_spec = spec_by_key.get(other_id)
                    if other_spec and other_spec.zone == Zone.PUBLIC and poly.distance(other_poly) < 2.0:
                        warnings.append(f"Privacy constraint: room '{room.name}' is directly adjacent to a public room")
                        break

        if len(wet_polygons) > 1:
            max_distance = max(
                first.distance(second)
                for index, first in enumerate(wet_polygons)
                for second in wet_polygons[index + 1 :]
            )
            details["wet_group_max_distance_ft"] = round(max_distance, 2)
            if max_distance > 30.0:
                warnings.append("Wet-area grouping check: wet rooms are widely dispersed")

        openings_by_room: Dict[str, int] = {}
        for opening in cbm.openings:
            room_name = opening.metadata.get("legacy", {}).get("room_name")
            if opening.opening_type == "window" and room_name:
                openings_by_room[room_name] = openings_by_room.get(room_name, 0) + 1
        for room in cbm.rooms:
            spec = spec_by_key.get(room.id)
            if spec and spec.requires_window and openings_by_room.get(room.name, 0) == 0:
                warnings.append(f"Ventilation/lighting check: room '{room.name}' has no window")

    @staticmethod
    def validate(
        cbm: CanonicalBuildingModel,
        site_constraints: Optional[SiteConstraints] = None,
        room_constraints: Optional[List[RoomConstraint]] = None,
    ) -> ArchitecturalValidationResult:
        errors: List[str] = []
        warnings: List[str] = []
        details: Dict[str, Any] = {}

        errors.extend(CBMAdapter.validate_cbm(cbm))
        pipeline = CBMValidationPipeline.run_validation(cbm)
        errors.extend(pipeline.errors)
        warnings.extend(pipeline.warnings)
        details.update(pipeline.details)

        if site_constraints is not None:
            bounds = site_constraints.buildable_bounds
        else:
            bounds = ArchitecturalGeometryValidator.buildable_bounds(cbm)
        min_x, min_y, max_x, max_y = bounds
        details["buildable_bounds"] = [float(value) for value in bounds]
        if max_x <= min_x or max_y <= min_y:
            errors.append("Setback configuration leaves no buildable footprint")
        else:
            buildable = box(min_x, min_y, max_x, max_y)
            for room in cbm.rooms:
                _, _, _, _, width, length = _room_bounds(room)
                if width <= TOLERANCE or length <= TOLERANCE:
                    errors.append(f"Room '{room.name}' has a non-positive width or length")
                if not buildable.covers(Polygon(room.polygon)):
                    errors.append(
                        f"Room '{room.name}' is outside the permitted buildable footprint after setbacks"
                    )

        ArchitecturalGeometryValidator._validate_walls(cbm, errors)
        ArchitecturalGeometryValidator._validate_stairs(cbm, errors, details)

        spec_by_key = {spec.key: spec for spec in (room_constraints or [])}
        ArchitecturalGeometryValidator._validate_architectural_constraints(cbm, spec_by_key, warnings, details)

        score = max(0.0, 100.0 - (len(errors) * 15.0) - (len(warnings) * 3.0))
        details["error_count"] = len(errors)
        details["warning_count"] = len(warnings)
        details["validated_rooms"] = len(cbm.rooms)
        details["validated_walls"] = len(cbm.walls)
        details["validated_openings"] = len(cbm.openings)
        return ArchitecturalValidationResult(
            is_valid=not errors,
            errors=errors,
            warnings=warnings,
            score=round(score, 1),
            details=details,
        )
