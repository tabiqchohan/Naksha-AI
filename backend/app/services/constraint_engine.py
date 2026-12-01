from __future__ import annotations

import json
from enum import Enum
from hashlib import sha1
from typing import Any, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, model_validator
from shapely.geometry import Polygon

from app.bylaws_config import DEFAULT_SETBACKS

Coordinate = Tuple[float, float]

PLOT_PRESETS: Dict[str, Dict[str, float]] = {
    "3_marla": {"width": 20.0, "length": 35.0, "marla": 3.0},
    "5_marla": {"width": 25.0, "length": 45.0, "marla": 5.0},
    "7_marla": {"width": 30.0, "length": 55.0, "marla": 7.0},
    "10_marla": {"width": 35.0, "length": 65.0, "marla": 10.0},
    "1_kanal": {"width": 50.0, "length": 90.0, "marla": 20.0},
    "mockup_50x60": {"width": 50.0, "length": 60.0, "marla": 13.3},
}

SETBACKS: Dict[str, float] = DEFAULT_SETBACKS
MIN_BUILDABLE_WIDTH = 10.0
MIN_BUILDABLE_LENGTH = 10.0


class GeometryConstraintError(ValueError):
    def __init__(self, message: str, reasons: Optional[List[str]] = None):
        super().__init__(message)
        self.reasons = reasons or [message]


class Zone(str, Enum):
    STAIR = "stair"
    PRIVATE = "private"
    WET = "wet"
    CIRCULATION = "circulation"
    PUBLIC = "public"
    SERVICE = "service"


class GeometryBrief(BaseModel):
    prompt: Optional[str] = None
    plot_width: float = Field(50.0, gt=0, le=500)
    plot_length: float = Field(60.0, gt=0, le=500)
    plot_preset: Optional[str] = Field(None, max_length=50)
    building_type: str = Field("house", max_length=40)
    bedrooms: int = Field(3, ge=0, le=20)
    bathrooms: int = Field(2, ge=0, le=20)
    floors: int = Field(1, ge=1, le=6)
    style: Optional[str] = Field(None, max_length=50)
    road_facing: Literal["north", "south", "east", "west"] = "east"
    llm_provider: Optional[str] = Field(None, max_length=32)
    bylaws_pack: Optional[str] = Field(None, max_length=64)


class SiteConstraints(BaseModel):
    plot_width: float = Field(..., gt=0)
    plot_length: float = Field(..., gt=0)
    boundary: List[Coordinate]
    setbacks: Dict[str, float]
    orientation: Literal["north", "south", "east", "west"]
    road_access: Dict[str, Any]
    marla_size: float = Field(..., gt=0)
    total_area_sqft: float = Field(..., gt=0)
    buildable_bounds: Tuple[float, float, float, float]
    buildable_polygon: List[Coordinate]


class RoomConstraint(BaseModel):
    key: str
    name: str
    room_type: str
    level_id: str
    floor_level: int
    min_width: float = Field(..., gt=0)
    max_width: float = Field(..., gt=0)
    min_length: float = Field(..., gt=0)
    max_length: float = Field(..., gt=0)
    min_area: float = Field(..., gt=0)
    max_area: Optional[float] = Field(None, gt=0)
    target_width: float = Field(..., gt=0)
    target_length: float = Field(..., gt=0)
    aspect_ratio_min: float = Field(0.5, gt=0)
    aspect_ratio_max: float = Field(4.0, gt=0)
    zone: Zone
    ordering: int = 0
    wet_group: bool = False
    required_adjacent: List[str] = Field(default_factory=list)
    prohibited_adjacent: List[str] = Field(default_factory=list)
    requires_door: bool = True
    requires_window: bool = True
    requires_exterior_wall: bool = False

    @model_validator(mode="after")
    def check_ranges(self) -> "RoomConstraint":
        if self.min_width > self.max_width:
            raise ValueError(f"Room '{self.key}' has min_width greater than max_width")
        if self.min_length > self.max_length:
            raise ValueError(f"Room '{self.key}' has min_length greater than max_length")
        if self.aspect_ratio_min > self.aspect_ratio_max:
            raise ValueError(f"Room '{self.key}' has invalid aspect ratio bounds")
        if self.max_area is not None and self.min_area > self.max_area:
            raise ValueError(f"Room '{self.key}' has min_area greater than max_area")
        return self

    @property
    def target_area(self) -> float:
        return round(self.target_width * self.target_length, 2)


def _rectangle(min_x: float, min_y: float, max_x: float, max_y: float) -> List[Coordinate]:
    return [
        (float(min_x), float(min_y)),
        (float(max_x), float(min_y)),
        (float(max_x), float(max_y)),
        (float(min_x), float(max_y)),
    ]


def _validate_polygon(coords: List[Coordinate], label: str) -> Polygon:
    if len(coords) < 3:
        raise GeometryConstraintError(f"{label} must have at least three vertices")
    polygon = Polygon(coords)
    if polygon.geom_type != "Polygon" or not polygon.is_valid or polygon.area <= 1e-3:
        raise GeometryConstraintError(f"{label} is not a valid polygon")
    return polygon


def stable_id(prefix: str, *parts: Any) -> str:
    payload = json.dumps(list(parts), sort_keys=True, separators=(",", ":"), default=str)
    return f"{prefix}_{sha1(payload.encode('utf-8')).hexdigest()[:12]}"


def build_site_constraints(brief: GeometryBrief) -> SiteConstraints:
    width = brief.plot_width
    length = brief.plot_length
    marla = round(width * length / 225.0, 1)
    if brief.plot_preset and brief.plot_preset in PLOT_PRESETS:
        preset = PLOT_PRESETS[brief.plot_preset]
        width = float(preset["width"])
        length = float(preset["length"])
        marla = float(preset["marla"])

    boundary = _rectangle(0.0, 0.0, width, length)
    _validate_polygon(boundary, "Plot boundary")

    min_x = SETBACKS["left"]
    min_y = SETBACKS["front"]
    max_x = width - SETBACKS["right"]
    max_y = length - SETBACKS["rear"]
    if max_x - min_x < MIN_BUILDABLE_WIDTH or max_y - min_y < MIN_BUILDABLE_LENGTH:
        raise GeometryConstraintError(
            f"Buildable footprint is impossible for a {width}x{length} ft plot with the required setbacks"
        )

    buildable_bounds = (float(min_x), float(min_y), float(max_x), float(max_y))
    buildable_polygon = _rectangle(*buildable_bounds)
    _validate_polygon(buildable_polygon, "Buildable footprint")

    return SiteConstraints(
        plot_width=width,
        plot_length=length,
        boundary=boundary,
        setbacks=dict(SETBACKS),
        orientation=brief.road_facing,
        road_access={
            "road_facing": brief.road_facing,
            "entrance_wall": brief.road_facing,
            "access_type": "frontage",
        },
        marla_size=marla,
        total_area_sqft=round(width * length, 2),
        buildable_bounds=buildable_bounds,
        buildable_polygon=buildable_polygon,
    )


def _dims(variant: str, room_type: str) -> Tuple[float, float, float, float, float, float, float]:
    compact = {
        "master_bedroom": (7.0, 7.0, 6.0, 12.0, 6.0, 12.0, 49.0),
        "bedroom": (7.0, 7.0, 5.0, 12.0, 5.0, 12.0, 49.0),
        "attached_bath": (5.0, 5.0, 4.0, 8.0, 4.0, 8.0, 25.0),
        "powder_room": (5.0, 5.0, 4.0, 8.0, 4.0, 8.0, 25.0),
        "kitchen": (6.0, 6.0, 5.0, 10.0, 5.0, 10.0, 36.0),
        "living_room": (8.0, 6.0, 6.0, 14.0, 5.0, 12.0, 48.0),
        "drawing_room": (7.0, 6.0, 5.0, 12.0, 5.0, 12.0, 42.0),
        "dining_room": (6.0, 6.0, 5.0, 10.0, 5.0, 10.0, 36.0),
        "corridor": (3.0, 6.0, 3.0, 4.0, 4.0, 14.0, 18.0),
        "staircase": (6.0, 8.0, 5.0, 8.0, 6.0, 10.0, 48.0),
        "store": (5.0, 6.0, 4.0, 9.0, 4.0, 10.0, 30.0),
        "shop": (10.0, 8.0, 8.0, 16.0, 7.0, 14.0, 80.0),
        "office": (8.0, 7.0, 6.0, 14.0, 6.0, 12.0, 56.0),
        "parking": (10.0, 10.0, 8.0, 16.0, 8.0, 16.0, 100.0),
    }
    standard = {
        "master_bedroom": (12.0, 10.0, 10.0, 18.0, 9.0, 16.0, 120.0),
        "bedroom": (10.0, 10.0, 8.0, 16.0, 8.0, 16.0, 100.0),
        "attached_bath": (6.0, 6.0, 5.0, 10.0, 5.0, 10.0, 36.0),
        "powder_room": (6.0, 5.0, 5.0, 9.0, 4.0, 9.0, 30.0),
        "kitchen": (10.0, 8.0, 8.0, 16.0, 7.0, 14.0, 80.0),
        "living_room": (12.0, 9.0, 9.0, 20.0, 8.0, 16.0, 108.0),
        "drawing_room": (10.0, 8.0, 8.0, 16.0, 7.0, 14.0, 80.0),
        "dining_room": (8.0, 8.0, 7.0, 14.0, 6.0, 14.0, 64.0),
        "corridor": (3.0, 10.0, 3.0, 4.0, 5.0, 20.0, 30.0),
        "staircase": (6.0, 8.0, 5.0, 8.0, 6.0, 10.0, 48.0),
        "store": (8.0, 8.0, 6.0, 12.0, 6.0, 12.0, 64.0),
        "shop": (12.0, 10.0, 10.0, 20.0, 8.0, 16.0, 120.0),
        "office": (10.0, 8.0, 8.0, 16.0, 7.0, 14.0, 80.0),
        "parking": (12.0, 18.0, 10.0, 20.0, 12.0, 22.0, 216.0),
    }
    table = compact if variant == "compact" else standard
    return table.get(room_type, table["bedroom"])


def _room_spec(
    key: str,
    name: str,
    room_type: str,
    floor_level: int,
    ordering: int,
    zone: Zone,
    variant: str,
    wet_group: bool = False,
    requires_exterior_wall: bool = False,
) -> RoomConstraint:
    target_w, target_l, min_w, max_w, min_l, max_l, min_area = _dims(variant, room_type)
    return RoomConstraint(
        key=key,
        name=name,
        room_type=room_type,
        level_id=f"lvl_{floor_level}",
        floor_level=floor_level,
        min_width=min_w,
        max_width=max_w,
        min_length=min_l,
        max_length=max_l,
        min_area=min_area,
        target_width=target_w,
        target_length=target_l,
        aspect_ratio_min=0.4 if room_type == "corridor" else 0.5,
        aspect_ratio_max=5.0 if room_type == "corridor" else 2.5,
        zone=zone,
        ordering=ordering,
        wet_group=wet_group,
        requires_exterior_wall=requires_exterior_wall,
    )


def _distribute(values: List[int], buckets: int) -> Dict[int, List[int]]:
    result: Dict[int, List[int]] = {index: [] for index in range(buckets)}
    for position, value in enumerate(values):
        result[position % buckets].append(value)
    return result


def _residential_specs(brief: GeometryBrief, site: SiteConstraints, variant: str) -> List[RoomConstraint]:
    specs: List[RoomConstraint] = []
    floors = brief.floors
    bedrooms = brief.bedrooms
    bathrooms = brief.bathrooms
    buildable_area = (site.buildable_bounds[2] - site.buildable_bounds[0]) * (
        site.buildable_bounds[3] - site.buildable_bounds[1]
    )

    bed_indices = list(range(bedrooms))
    bath_indices = list(range(bathrooms))
    if floors == 1:
        bed_by_floor = {0: bed_indices}
        bath_by_floor = {0: bath_indices}
    else:
        ground_beds = [bed_indices[0]] if bed_indices else []
        ground_baths = [bath_indices[0]] if bath_indices else []
        remaining_beds = bed_indices[1:]
        remaining_baths = bath_indices[1:]
        bed_by_floor = {0: ground_beds}
        bath_by_floor = {0: ground_baths}
        for floor in range(1, floors):
            bed_by_floor[floor] = remaining_beds[floor - 1 :: floors - 1]
            bath_by_floor[floor] = remaining_baths[floor - 1 :: floors - 1]

    for floor in range(floors):
        if floors > 1:
            specs.append(
                _room_spec(
                    f"l{floor}_stair", f"FLOOR {floor + 1} STAIRCASE", "staircase", floor, 0, Zone.STAIR, variant
                )
            )
        for offset, index in enumerate(bed_by_floor.get(floor, [])):
            room_type = "master_bedroom" if index == 0 and floor == 0 else "bedroom"
            label = "MASTER BEDROOM" if room_type == "master_bedroom" else f"BEDROOM {index + 1}"
            specs.append(
                _room_spec(
                    f"l{floor}_bed_{index}",
                    label if floor == 0 else f"FLOOR {floor + 1} {label}",
                    room_type,
                    floor,
                    10 + offset,
                    Zone.PRIVATE,
                    variant,
                )
            )
        for offset, index in enumerate(bath_by_floor.get(floor, [])):
            ordering = 20 if offset == 0 else 70 + offset
            specs.append(
                _room_spec(
                    f"l{floor}_bath_{index}",
                    f"FLOOR {floor + 1} BATH {index + 1}" if floor else f"BATH {index + 1}",
                    "attached_bath",
                    floor,
                    ordering,
                    Zone.WET,
                    variant,
                    wet_group=True,
                )
            )
        if floor == 0:
            needs_corridor = len(specs) >= 3 or floors > 1
            if needs_corridor:
                specs.append(
                    _room_spec("l0_corridor", "GROUND CORRIDOR", "corridor", 0, 30, Zone.CIRCULATION, variant)
                )
            kitchen_spec = _room_spec(
                "l0_kitchen",
                "KITCHEN",
                "kitchen",
                0,
                40,
                Zone.WET,
                variant,
                wet_group=True,
                requires_exterior_wall=True,
            )
            kitchen_spec.required_adjacent = ["l0_living"]
            specs.append(kitchen_spec)
            specs.append(
                _room_spec(
                    "l0_living",
                    "LIVING ROOM",
                    "living_room",
                    0,
                    50,
                    Zone.PUBLIC,
                    variant,
                    requires_exterior_wall=True,
                )
            )
            if buildable_area >= 650 and bedrooms <= 4:
                specs.append(
                    _room_spec("l0_dining", "DINING ROOM", "dining_room", 0, 60, Zone.PUBLIC, variant)
                )
            if buildable_area >= 1000:
                specs.append(
                    _room_spec("l0_store", "STORE", "store", 0, 80, Zone.SERVICE, variant)
                )
        else:
            if not bed_by_floor.get(floor):
                specs.append(
                    _room_spec(
                        f"l{floor}_office",
                        f"FLOOR {floor + 1} STUDY",
                        "office",
                        floor,
                        15,
                        Zone.PRIVATE,
                        variant,
                    )
                )
            if len(specs) >= 4:
                specs.append(
                    _room_spec(
                        f"l{floor}_corridor",
                        f"FLOOR {floor + 1} CORRIDOR",
                        "corridor",
                        floor,
                        30,
                        Zone.CIRCULATION,
                        variant,
                    )
                )
            if buildable_area >= 650:
                specs.append(
                    _room_spec(
                        f"l{floor}_drawing",
                        f"FLOOR {floor + 1} DRAWING ROOM",
                        "drawing_room",
                        floor,
                        50,
                        Zone.PUBLIC,
                        variant,
                    )
                )
    return specs


def _commercial_specs(brief: GeometryBrief, site: SiteConstraints, variant: str) -> List[RoomConstraint]:
    specs: List[RoomConstraint] = []
    buildable_area = (site.buildable_bounds[2] - site.buildable_bounds[0]) * (
        site.buildable_bounds[3] - site.buildable_bounds[1]
    )
    for floor in range(brief.floors):
        if brief.floors > 1:
            specs.append(
                _room_spec(
                    f"l{floor}_stair", f"FLOOR {floor + 1} STAIRCASE", "staircase", floor, 0, Zone.STAIR, variant
                )
            )
        if brief.building_type == "warehouse":
            specs.append(
                _room_spec(
                    f"l{floor}_store",
                    f"FLOOR {floor + 1} STORAGE" if floor else "STORAGE",
                    "store",
                    floor,
                    10,
                    Zone.SERVICE,
                    variant,
                )
            )
            specs.append(
                _room_spec(
                    f"l{floor}_office",
                    f"FLOOR {floor + 1} OFFICE" if floor else "OFFICE",
                    "office",
                    floor,
                    20,
                    Zone.PRIVATE,
                    variant,
                )
            )
        else:
            unit_type = "shop" if floor == 0 else "office"
            unit_name = "SHOP" if floor == 0 else "OFFICE"
            unit_count = 1 if brief.building_type == "shop" else (2 if buildable_area >= 500 else 1)
            for index in range(unit_count):
                specs.append(
                    _room_spec(
                        f"l{floor}_unit_{index}",
                        f"FLOOR {floor + 1} {unit_name} {index + 1}" if floor else f"{unit_name} {index + 1}",
                        unit_type,
                        floor,
                        10 + index,
                        Zone.PUBLIC,
                        variant,
                        requires_exterior_wall=True,
                    )
                )
        specs.append(
            _room_spec(
                f"l{floor}_bath",
                f"FLOOR {floor + 1} TOILET" if floor else "TOILET",
                "attached_bath",
                floor,
                40,
                Zone.WET,
                variant,
                wet_group=True,
            )
        )
        specs.append(
            _room_spec(
                f"l{floor}_corridor",
                f"FLOOR {floor + 1} CORRIDOR" if floor else "GROUND CORRIDOR",
                "corridor",
                floor,
                30,
                Zone.CIRCULATION,
                variant,
            )
        )
        if buildable_area >= 900 and brief.building_type == "plaza":
            specs.append(
                _room_spec(f"l{floor}_store", f"FLOOR {floor + 1} STORE", "store", floor, 60, Zone.SERVICE, variant)
            )
    return specs


def build_room_constraints(brief: GeometryBrief, site: SiteConstraints) -> List[RoomConstraint]:
    buildable_area = (site.buildable_bounds[2] - site.buildable_bounds[0]) * (
        site.buildable_bounds[3] - site.buildable_bounds[1]
    )
    variant = "compact" if buildable_area < 800 else "standard"
    if brief.building_type in {"plaza", "shop", "warehouse"}:
        specs = _commercial_specs(brief, site, variant)
    else:
        specs = _residential_specs(brief, site, variant)

    by_level: Dict[int, float] = {}
    for spec in specs:
        by_level[spec.floor_level] = by_level.get(spec.floor_level, 0.0) + spec.min_area
    for floor, required_area in by_level.items():
        if required_area > buildable_area + 1e-6:
            raise GeometryConstraintError(
                f"Floor {floor} requires at least {required_area:.0f} sqft but the buildable footprint is only {buildable_area:.0f} sqft"
            )
    return specs
