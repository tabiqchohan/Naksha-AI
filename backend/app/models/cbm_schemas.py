from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, field_validator, model_validator

from app.bylaws_config import DEFAULT_SETBACKS

CBM_SCHEMA_VERSION = "1.1.0"
SUPPORTED_CBM_VERSIONS: Tuple[str, ...] = ("1.0.0", "1.1.0")

Coordinate = Tuple[float, float]


class MaterialReference(BaseModel):
    material_id: str = Field(..., description="Stable reusable material identifier")
    name: str = Field(..., description="Material display name")
    category: str = Field("general", description="Material category")
    unit: Optional[str] = Field(None, description="Measurement unit for the material")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SiteGeometry(BaseModel):
    site_id: str = Field("site_primary", description="Stable site identifier")
    plot_width: float = Field(..., gt=0, description="Plot width in feet")
    plot_length: float = Field(..., gt=0, description="Plot length in feet")
    unit: str = Field("feet", description="Canonical length unit")
    marla_size: Optional[float] = None
    total_area_sqft: Optional[float] = None
    boundary: Optional[List[Coordinate]] = Field(None, description="Canonical site boundary polygon")
    orientation: Optional[Literal["north", "south", "east", "west"]] = Field(None, description="Site orientation")
    road_access: Optional[Dict[str, Any]] = Field(None, description="Road and access information")
    setbacks: Dict[str, float] = Field(
        default_factory=lambda: dict(DEFAULT_SETBACKS),
        description="Setbacks in feet",
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def apply_site_defaults(self) -> "SiteGeometry":
        if self.boundary is None:
            self.boundary = [
                (0.0, 0.0),
                (float(self.plot_width), 0.0),
                (float(self.plot_width), float(self.plot_length)),
                (0.0, float(self.plot_length)),
            ]
        if self.total_area_sqft is None:
            self.total_area_sqft = round(float(self.plot_width) * float(self.plot_length), 2)
        return self


class BuildingLevel(BaseModel):
    level_id: str = Field(..., description="Stable level identifier")
    index: int = Field(..., description="0 for ground, 1 for first floor, etc.")
    name: str = Field(..., description="Level display name")
    elevation: float = Field(0.0, description="Elevation from ground in feet")
    height: float = Field(11.0, gt=0, description="Floor-to-floor height in feet")
    floor_to_floor_height: Optional[float] = Field(None, description="Explicit floor-to-floor height")
    slab_thickness: float = Field(0.75, gt=0, description="Slab thickness in feet")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def apply_level_defaults(self) -> "BuildingLevel":
        if self.floor_to_floor_height is None:
            self.floor_to_floor_height = self.height
        return self


class WallSegment(BaseModel):
    id: str = Field(..., description="Stable wall identifier")
    level_id: str = Field(..., description="Associated level ID")
    start: Coordinate = Field(..., description="(x, y) start coordinates in feet")
    end: Coordinate = Field(..., description="(x, y) end coordinates in feet")
    thickness: float = Field(0.75, gt=0, description="Wall thickness in feet")
    height: float = Field(11.0, gt=0, description="Wall height in feet")
    wall_type: Literal["exterior", "interior", "partition", "boundary"] = Field("exterior")
    material: str = Field("brick_masonry", description="Legacy-compatible material name")
    material_id: Optional[str] = Field(None, description="Reference to a reusable material")
    owner_room_id: Optional[str] = Field(None, description="Deterministic owner room for shared walls")
    shared_with_room_ids: List[str] = Field(default_factory=list, description="Rooms sharing this wall")
    shared_wall_id: Optional[str] = Field(None, description="Stable shared-wall identity")
    is_shared: bool = Field(False, description="True when more than one room bounds this wall")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RoomPolygon(BaseModel):
    id: str = Field(..., description="Stable room identifier")
    level_id: str = Field(..., description="Associated level ID")
    name: str = Field(..., description="Room name")
    room_type: str = Field(..., description="Normalized room type")
    polygon: List[Coordinate] = Field(..., description="Room boundary vertices in feet")
    area_sqft: float = Field(..., description="Calculated area in sq ft")
    dimensions: Dict[str, float] = Field(default_factory=dict, description="Supported width/length dimensions")
    color: Optional[str] = None
    ceiling_height: Optional[float] = None
    furniture: List[Dict[str, Any]] = Field(default_factory=list, description="Legacy-compatible furniture payload")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Opening(BaseModel):
    id: str = Field(..., description="Stable opening identifier")
    wall_id: str = Field(..., description="Host wall ID")
    level_id: str = Field(..., description="Associated level ID")
    opening_type: Literal["door", "window", "ventilator", "arch"] = Field("door")
    offset_from_start: float = Field(..., description="Distance from wall start point in feet")
    width: float = Field(3.5, gt=0, description="Opening width in feet")
    height: float = Field(7.0, gt=0, description="Opening height in feet")
    sill_height: float = Field(0.0, ge=0, description="Sill height from floor in feet")
    swing: Optional[Literal["inward_left", "inward_right", "outward", "sliding"]] = "inward_left"
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Legacy-compatible opening metadata")


class FloorSlab(BaseModel):
    id: str = Field(..., description="Stable slab identifier")
    level_id: str = Field(..., description="Associated level ID")
    polygon: List[Coordinate] = Field(..., description="Slab perimeter polygon vertices")
    thickness: float = Field(0.75, gt=0, description="Slab thickness in feet")
    material: str = Field("reinforced_concrete", description="Legacy-compatible material name")
    material_id: Optional[str] = Field(None, description="Reference to a reusable material")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CeilingPanel(BaseModel):
    id: str = Field(..., description="Stable ceiling identifier")
    level_id: str = Field(..., description="Associated level ID")
    polygon: List[Coordinate] = Field(..., description="Ceiling perimeter polygon vertices")
    thickness: float = Field(0.5, gt=0, description="Ceiling thickness in feet")
    material: str = Field("gypsum_board", description="Legacy-compatible material name")
    material_id: Optional[str] = Field(None, description="Reference to a reusable material")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class StairFlight(BaseModel):
    id: str = Field(..., description="Stable staircase identifier")
    level_id: str = Field(..., description="Starting level ID")
    target_level_id: str = Field(..., description="Destination level ID")
    start_point: Coordinate
    end_point: Coordinate
    width: float = Field(3.5, gt=0, description="Stair width in feet")
    riser_count: int = Field(18, gt=0, description="Total risers")
    rise: Optional[float] = Field(None, description="Vertical rise in feet")
    run: Optional[float] = Field(None, description="Horizontal run in feet")
    tread_count: Optional[int] = Field(None, description="Number of treads")
    connected_level_ids: List[str] = Field(default_factory=list, description="Explicit connected levels")
    connection_id: Optional[str] = Field(None, description="Stable connection identifier")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RoofStructure(BaseModel):
    id: str = Field(..., description="Stable roof identifier")
    roof_type: Literal["flat_parapet", "gable", "hip", "dome"] = Field("flat_parapet")
    overhang: float = Field(1.0, ge=0, description="Roof overhang in feet")
    pitch_angle: float = Field(0.0, description="Roof pitch angle in degrees")
    elevation: Optional[float] = Field(None, description="Roof elevation in feet")
    polygon: Optional[List[Coordinate]] = Field(None, description="Roof footprint polygon")
    dimensions: Dict[str, float] = Field(default_factory=dict, description="Roof dimensions")
    material: str = Field("reinforced_concrete", description="Legacy-compatible material name")
    material_id: Optional[str] = Field(None, description="Reference to a reusable material")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CanonicalBuildingModel(BaseModel):
    schema_version: str = Field(CBM_SCHEMA_VERSION, description="CBM schema version")
    project_id: str = Field(..., description="Project identifier")
    title: str = Field(..., description="Project title")
    description: Optional[str] = None
    unit_system: str = Field("feet", description="Canonical unit system")
    coordinate_system: str = Field("plot_origin_bottom_left", description="Canonical coordinate convention")
    site: SiteGeometry
    levels: List[BuildingLevel] = Field(default_factory=list)
    walls: List[WallSegment] = Field(default_factory=list)
    rooms: List[RoomPolygon] = Field(default_factory=list)
    openings: List[Opening] = Field(default_factory=list)
    slabs: List[FloorSlab] = Field(default_factory=list)
    ceilings: List[CeilingPanel] = Field(default_factory=list)
    stairs: List[StairFlight] = Field(default_factory=list)
    roof: Optional[RoofStructure] = None
    materials: List[MaterialReference] = Field(default_factory=list)
    material_estimate: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, value: str) -> str:
        if value not in SUPPORTED_CBM_VERSIONS:
            raise ValueError(
                f"Unsupported CBM schema version '{value}'. Supported versions: {', '.join(SUPPORTED_CBM_VERSIONS)}"
            )
        return value
