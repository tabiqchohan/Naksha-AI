from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.cbm_schemas import CanonicalBuildingModel


ESTIMATOR_VERSION = "nakshai.boq.v1"
QUANTITY_SCHEMA_VERSION = "nakshai.boq.quantities.v1"
ESTIMATE_SCHEMA_VERSION = "nakshai.boq.estimate.v1"


class M7Assumptions(BaseModel):
    foundation_depth_ft: float = Field(1.5, gt=0)
    foundation_width_factor: float = Field(1.5, gt=0)
    pcc_thickness_ft: float = Field(0.25, gt=0)
    default_slab_thickness_ft: float = Field(0.75, gt=0)
    concrete_mix_cement_ratio: float = Field(1.0, gt=0)
    concrete_mix_sand_ratio: float = Field(2.0, gt=0)
    concrete_mix_aggregate_ratio: float = Field(4.0, gt=0)
    cement_bag_volume_cft: float = Field(1.25, gt=0)
    brick_length_ft: float = Field(0.75, gt=0)
    brick_width_ft: float = Field(0.375, gt=0)
    brick_height_ft: float = Field(0.25, gt=0)
    brick_wastage_pct: float = Field(5.0, ge=0)
    flooring_wastage_pct: float = Field(5.0, ge=0)
    plaster_faces: int = Field(2, ge=1)
    plaster_thickness_ft: float = Field(0.05, gt=0)
    steel_kg_per_cu_ft_concrete: float = Field(6.0, gt=0)
    roofing_wastage_pct: float = Field(5.0, ge=0)
    electrical_allowance_per_sqft: float = Field(140.0, ge=0)
    plumbing_allowance_per_sqft: float = Field(180.0, ge=0)
    usd_conversion_rate: float = Field(278.0, gt=0)

    @field_validator(
        "foundation_depth_ft",
        "foundation_width_factor",
        "pcc_thickness_ft",
        "default_slab_thickness_ft",
        "cement_bag_volume_cft",
        "brick_length_ft",
        "brick_width_ft",
        "brick_height_ft",
        "plaster_thickness_ft",
        "steel_kg_per_cu_ft_concrete",
        "usd_conversion_rate",
    )
    @classmethod
    def finite_positive(cls, value: float) -> float:
        if value != value or value == float("inf"):
            raise ValueError("Assumption must be a finite positive number")
        return value


class RateProfile(BaseModel):
    profile_id: str
    region: str
    currency: str
    rate_source: str = "user-provided; not market verified"
    effective_date: str
    fx_rate_to_usd: Optional[float] = None
    rates: Dict[str, float] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("profile_id", "region", "currency", "rate_source", "effective_date")
    @classmethod
    def non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Rate profile text fields cannot be empty")
        return value


class EstimateRequest(BaseModel):
    cbm: CanonicalBuildingModel
    assumptions: Optional[M7Assumptions] = None
    rate_profile: Optional[RateProfile] = None
    rate_profile_id: Optional[str] = None
    manual_rate_overrides: Dict[str, float] = Field(default_factory=dict)
    project_id: Optional[str] = None
    save_snapshot: bool = False


class EstimateSnapshot(BaseModel):
    snapshot_id: str
    estimator_version: str
    created_at: str
    source_project_id: str
    source_cbm_project_id: str
    cbm_fingerprint: str
    cbm_schema_version: str
    validation_status: str
    quantity_schema: str
    quantities: Dict[str, Any]
    assumptions: Dict[str, Any]
    rate_profile: Dict[str, Any]
    manual_rate_overrides: Dict[str, float]
    rate_table: list
    priced_items: list
    labour_items: list
    other_cost_items: list
    totals: Dict[str, Any]
    legacy_material_estimate: Dict[str, Any]


PAKISTAN_USER_PROVIDED_V1 = RateProfile(
    profile_id="pakistan_user_provided_v1",
    region="Pakistan",
    currency="PKR",
    rate_source="user-provided reference rates; not market verified",
    effective_date="2026-01-01",
    fx_rate_to_usd=278.0,
    rates={
        "excavation": 120.0,
        "pcc": 450.0,
        "footing_concrete": 850.0,
        "slab_concrete": 920.0,
        "bricks": 16.0,
        "cement": 1350.0,
        "sand": 45.0,
        "aggregate": 115.0,
        "steel": 265.0,
        "plaster": 55.0,
        "flooring": 280.0,
        "door": 28000.0,
        "window": 18000.0,
        "ventilator": 6000.0,
        "arch": 14000.0,
        "roofing": 220.0,
        "electrical": 140.0,
        "plumbing": 180.0,
        "labor_excavation": 80.0,
        "labor_pcc": 110.0,
        "labor_footing_concrete": 130.0,
        "labor_slab_concrete": 120.0,
        "labor_masonry": 12.0,
        "labor_plaster": 18.0,
        "labor_flooring": 45.0,
        "labor_joinery": 3500.0,
        "labor_roofing": 35.0,
        "labor_electrical": 40.0,
        "labor_plumbing": 55.0,
    },
    metadata={"profile_kind": "user_provided", "market_verified": False},
)

INTERNATIONAL_USD_USER_PROVIDED_V1 = RateProfile(
    profile_id="international_usd_user_provided_v1",
    region="International",
    currency="USD",
    rate_source="user-provided reference rates; not market verified",
    effective_date="2026-01-01",
    fx_rate_to_usd=1.0,
    rates={
        "excavation": 0.45,
        "pcc": 1.7,
        "footing_concrete": 3.2,
        "slab_concrete": 3.5,
        "bricks": 0.06,
        "cement": 5.0,
        "sand": 0.18,
        "aggregate": 0.42,
        "steel": 1.0,
        "plaster": 0.2,
        "flooring": 1.05,
        "door": 105.0,
        "window": 68.0,
        "ventilator": 23.0,
        "arch": 52.0,
        "roofing": 0.82,
        "electrical": 0.52,
        "plumbing": 0.68,
        "labor_excavation": 0.3,
        "labor_pcc": 0.42,
        "labor_footing_concrete": 0.5,
        "labor_slab_concrete": 0.45,
        "labor_masonry": 0.05,
        "labor_plaster": 0.07,
        "labor_flooring": 0.17,
        "labor_joinery": 13.0,
        "labor_roofing": 0.13,
        "labor_electrical": 0.15,
        "labor_plumbing": 0.2,
    },
    metadata={"profile_kind": "user_provided", "market_verified": False},
)

DEFAULT_RATE_PROFILES = {
    PAKISTAN_USER_PROVIDED_V1.profile_id: PAKISTAN_USER_PROVIDED_V1,
    INTERNATIONAL_USD_USER_PROVIDED_V1.profile_id: INTERNATIONAL_USD_USER_PROVIDED_V1,
}
