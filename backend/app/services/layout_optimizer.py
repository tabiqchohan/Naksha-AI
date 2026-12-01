from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field
from shapely.geometry import Polygon, box

from app.services.constraint_engine import (
    GeometryConstraintError,
    RoomConstraint,
    SiteConstraints,
    Zone,
    stable_id,
)

TOLERANCE = 1e-6

STRATEGIES: List[Tuple[str, Optional[List[Zone]]]] = [
    ("explicit_order", None),
    ("balanced", [Zone.STAIR, Zone.PRIVATE, Zone.WET, Zone.CIRCULATION, Zone.PUBLIC, Zone.SERVICE]),
    ("public_first", [Zone.STAIR, Zone.PUBLIC, Zone.WET, Zone.CIRCULATION, Zone.PRIVATE, Zone.SERVICE]),
    ("wet_grouped", [Zone.STAIR, Zone.WET, Zone.CIRCULATION, Zone.SERVICE, Zone.PRIVATE, Zone.PUBLIC]),
]


class CandidateError(ValueError):
    pass


class CandidateRoom(BaseModel):
    key: str
    name: str
    room_type: str
    level_id: str
    floor_level: int
    x: float
    y: float
    width: float
    length: float
    zone: Zone
    ordering: int

    @property
    def polygon(self) -> Polygon:
        return box(self.x, self.y, self.x + self.width, self.y + self.length)


class CandidateOpening(BaseModel):
    id: str
    room_key: str
    room_name: str
    opening_type: str
    wall: str
    position: float
    width: float


class LayoutCandidate(BaseModel):
    strategy: str
    rooms: List[CandidateRoom] = Field(default_factory=list)
    openings: List[CandidateOpening] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    score: float = 0.0
    details: Dict[str, Any] = Field(default_factory=dict)


def _dimensions_for_spec(spec: RoomConstraint, site: SiteConstraints) -> Optional[Tuple[float, float]]:
    min_x, min_y, max_x, max_y = site.buildable_bounds
    buildable_width = max_x - min_x
    buildable_height = max_y - min_y
    limit_width = min(spec.max_width, buildable_width)
    limit_length = min(spec.max_length, buildable_height)
    width = min(spec.target_width, limit_width)
    length = min(spec.target_length, limit_length)
    if width < spec.min_width or length < spec.min_length:
        return None
    if width * length + TOLERANCE < spec.min_area:
        required_length = spec.min_area / width
        length = min(limit_length, max(length, required_length))
        if width * length + TOLERANCE < spec.min_area:
            width = min(limit_width, spec.min_area / length)
            if width * length + TOLERANCE < spec.min_area:
                return None
    return round(width, 4), round(length, 4)


def _ordered_specs(specs: List[RoomConstraint], zones: Optional[List[Zone]]) -> List[RoomConstraint]:
    if zones is None:
        return sorted(specs, key=lambda spec: (spec.ordering, -spec.target_width, spec.key))
    priority = {zone: index for index, zone in enumerate(zones)}
    return sorted(
        specs,
        key=lambda spec: (priority.get(spec.zone, 99), spec.ordering, -spec.target_width, spec.key),
    )


def _pack_level(specs: List[RoomConstraint], site: SiteConstraints, zones: Optional[List[Zone]]) -> List[CandidateRoom]:
    min_x, min_y, max_x, max_y = site.buildable_bounds
    x, y = min_x, min_y
    row_height = 0.0
    rooms: List[CandidateRoom] = []
    for spec in _ordered_specs(specs, zones):
        dimensions = _dimensions_for_spec(spec, site)
        if dimensions is None:
            raise CandidateError(f"Room '{spec.name}' cannot fit its minimum dimensions in the buildable footprint")
        width, length = dimensions
        if row_height > 0 and x + width > max_x + TOLERANCE:
            x = min_x
            y += row_height
            row_height = 0.0
        if x + width > max_x + TOLERANCE or y + length > max_y + TOLERANCE:
            raise CandidateError(f"Room '{spec.name}' does not fit within the buildable footprint")
        rooms.append(
            CandidateRoom(
                key=spec.key,
                name=spec.name,
                room_type=spec.room_type,
                level_id=spec.level_id,
                floor_level=spec.floor_level,
                x=round(x, 4),
                y=round(y, 4),
                width=width,
                length=length,
                zone=spec.zone,
                ordering=spec.ordering,
            )
        )
        x += width
        row_height = max(row_height, length)
    return rooms


def _build_openings(rooms: List[CandidateRoom], project_id: str) -> List[CandidateOpening]:
    openings: List[CandidateOpening] = []
    for room in rooms:
        door_width = min(2.5, max(1.5, round(room.width - 1.0, 2)))
        door_width = min(door_width, room.width)
        door_position = 0.25
        openings.append(
            CandidateOpening(
                id=stable_id("door", project_id, room.key),
                room_key=room.key,
                room_name=room.name,
                opening_type="door",
                wall="south",
                position=door_position,
                width=round(door_width, 2),
            )
        )
        window_width = min(2.0, max(1.0, round(room.width - 1.5, 2)))
        window_width = min(window_width, room.width)
        window_position = 0.125
        openings.append(
            CandidateOpening(
                id=stable_id("window", project_id, room.key),
                room_key=room.key,
                room_name=room.name,
                opening_type="window",
                wall="north",
                position=window_position,
                width=round(window_width, 2),
            )
        )
    return openings


def generate_candidates(
    project_id: str,
    site: SiteConstraints,
    specs: List[RoomConstraint],
) -> List[LayoutCandidate]:
    by_level: Dict[int, List[RoomConstraint]] = {}
    for spec in specs:
        by_level.setdefault(spec.floor_level, []).append(spec)

    candidates: List[LayoutCandidate] = []
    for strategy, zones in STRATEGIES:
        candidate = LayoutCandidate(strategy=strategy)
        try:
            for level in sorted(by_level):
                candidate.rooms.extend(_pack_level(by_level[level], site, zones))
            candidate.rooms.sort(key=lambda room: (room.floor_level, room.key))
            candidate.openings = _build_openings(candidate.rooms, project_id)
            candidate.details["packed_levels"] = sorted(by_level)
            candidate.details["project_id"] = project_id
        except CandidateError as exc:
            candidate.errors.append(str(exc))
        candidates.append(candidate)
    return candidates


def score_candidate(
    candidate: LayoutCandidate,
    specs: List[RoomConstraint],
) -> LayoutCandidate:
    spec_by_key = {spec.key: spec for spec in specs}
    room_by_key = {room.key: room for room in candidate.rooms}
    errors: List[str] = []
    warnings: List[str] = []

    for room in candidate.rooms:
        spec = spec_by_key.get(room.key)
        if spec is None:
            errors.append(f"Room '{room.name}' has no matching constraint specification")
            continue
        if room.width < spec.min_width or room.length < spec.min_length:
            errors.append(f"Room '{room.name}' violates minimum dimension constraints")
        if spec.max_area is not None and room.width * room.length > spec.max_area + TOLERANCE:
            errors.append(f"Room '{room.name}' violates maximum area constraints")
        ratio = max(room.width / room.length, room.length / room.width)
        if ratio < spec.aspect_ratio_min or ratio > spec.aspect_ratio_max:
            warnings.append(f"Room '{room.name}' has an inefficient aspect ratio")

    for room in candidate.rooms:
        spec = spec_by_key.get(room.key)
        if spec is None:
            continue
        for required in spec.required_adjacent:
            target = room_by_key.get(required)
            if target is not None and room.polygon.distance(target.polygon) > 10.0:
                warnings.append(f"Adjacency constraint: room '{room.name}' is not near '{required}'")
        for prohibited in spec.prohibited_adjacent:
            target = room_by_key.get(prohibited)
            if target is not None and room.polygon.distance(target.polygon) < 2.0:
                warnings.append(f"Privacy constraint: room '{room.name}' must not adjoin '{prohibited}'")

        corridors = [item for item in candidate.rooms if item.zone == Zone.CIRCULATION and item.floor_level == room.floor_level]
        if corridors and room.zone != Zone.CIRCULATION and room.zone != Zone.STAIR:
            if min(room.polygon.distance(item.polygon) for item in corridors) > 18.0:
                warnings.append(f"Circulation constraint: room '{room.name}' is too far from a corridor")

    wet_rooms = [room for room in candidate.rooms if room.zone == Zone.WET]
    if len(wet_rooms) > 1:
        max_distance = max(
            first.polygon.distance(second.polygon)
            for index, first in enumerate(wet_rooms)
            for second in wet_rooms[index + 1 :]
        )
        if max_distance > 30.0:
            warnings.append("Wet-area grouping constraint: wet rooms are widely dispersed")

    window_rooms = {opening.room_key for opening in candidate.openings if opening.opening_type == "window"}
    for room in candidate.rooms:
        spec = spec_by_key.get(room.key)
        if spec and spec.requires_window and room.key not in window_rooms:
            warnings.append(f"Ventilation/lighting constraint: room '{room.name}' has no window")

    candidate.errors.extend(error for error in errors if error not in candidate.errors)
    candidate.warnings.extend(warning for warning in warnings if warning not in candidate.warnings)
    candidate.score = max(0.0, 100.0 - (len(candidate.errors) * 25.0) - (len(candidate.warnings) * 4.0))
    return candidate


def repair_candidate(candidate: LayoutCandidate, site: SiteConstraints) -> LayoutCandidate:
    min_x, min_y, max_x, max_y = site.buildable_bounds
    repaired: List[CandidateRoom] = []
    repair_count = 0
    errors: List[str] = list(candidate.errors)

    for room in candidate.rooms:
        if room.width > max_x - min_x + TOLERANCE or room.length > max_y - min_y + TOLERANCE:
            errors.append(f"Room '{room.name}' is too large to repair deterministically")
            repaired.append(room)
            continue
        new_x = min(max(room.x, min_x), max_x - room.width)
        new_y = min(max(room.y, min_y), max_y - room.length)
        if abs(new_x - room.x) > TOLERANCE or abs(new_y - room.y) > TOLERANCE:
            repair_count += 1
        repaired.append(room.model_copy(update={"x": round(new_x, 4), "y": round(new_y, 4)}))

    for index, first in enumerate(repaired):
        for second in repaired[index + 1 :]:
            if first.floor_level != second.floor_level:
                continue
            if first.polygon.intersection(second.polygon).area > TOLERANCE:
                errors.append(f"Candidate repair left an overlap between '{first.name}' and '{second.name}'")

    result = candidate.model_copy(
        update={
            "rooms": repaired,
            "openings": _build_openings(repaired, str(candidate.details.get("project_id", candidate.strategy))),
            "errors": list(dict.fromkeys(errors)),
            "details": {**candidate.details, "repair_count": repair_count, "repaired": repair_count > 0},
        }
    )
    return result


class LayoutOptimizer:
    @staticmethod
    def optimize(
        project_id: str,
        site: SiteConstraints,
        specs: List[RoomConstraint],
    ) -> Tuple[LayoutCandidate, List[LayoutCandidate]]:
        accepted: List[LayoutCandidate] = []
        rejected: List[LayoutCandidate] = []
        for candidate in generate_candidates(project_id, site, specs):
            if candidate.errors:
                rejected.append(candidate)
                continue
            repaired = repair_candidate(candidate, site)
            if repaired.errors:
                rejected.append(repaired)
                continue
            score_candidate(repaired, specs)
            if repaired.errors:
                rejected.append(repaired)
                continue
            accepted.append(repaired)

        if not accepted:
            reasons = [
                f"{candidate.strategy}: {'; '.join(candidate.errors) or 'candidate rejected'}"
                for candidate in rejected
            ]
            raise GeometryConstraintError("No valid layout candidate could be generated", reasons)

        accepted.sort(key=lambda candidate: (-candidate.score, candidate.strategy))
        return accepted[0], rejected
