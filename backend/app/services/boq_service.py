import copy
import csv
import io
import json
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from shapely.geometry import Polygon

from app.models.boq_schemas import (
    DEFAULT_RATE_PROFILES,
    ESTIMATE_SCHEMA_VERSION,
    ESTIMATOR_VERSION,
    QUANTITY_SCHEMA_VERSION,
    M7Assumptions,
    RateProfile,
)
from app.models.cbm_schemas import CanonicalBuildingModel
from app.services.architectural_drawing_service import (
    _deduplicate_walls,
    _fingerprint,
    _solid_intervals,
    _wall_length,
)
from app.services.cbm_adapter import CBMAdapter


Point = Tuple[float, float]

CATEGORY_ORDER = [
    "excavation",
    "concrete",
    "masonry",
    "steel",
    "cement",
    "sand",
    "aggregate",
    "plaster",
    "flooring",
    "paint",
    "doors",
    "windows",
    "ventilator",
    "arch",
    "roofing",
    "electrical",
    "plumbing",
]

RATE_METADATA = {
    "excavation": ("Foundation excavation", "cu ft"),
    "pcc": ("Plain cement concrete", "cu ft"),
    "footing_concrete": ("Footing and tie-beam concrete", "cu ft"),
    "slab_concrete": ("Floor slab concrete", "cu ft"),
    "bricks": ("Brick masonry units", "nos"),
    "cement": ("Cement", "bags"),
    "sand": ("Sand", "cu ft"),
    "aggregate": ("Aggregate / crush", "cu ft"),
    "steel": ("Reinforcing steel", "kg"),
    "plaster": ("Wall and ceiling plaster", "sq ft"),
    "flooring": ("Floor finish", "sq ft"),
    "paint": ("Wall and ceiling paint", "sq ft"),
    "door": ("Door units", "nos"),
    "window": ("Window units", "nos"),
    "ventilator": ("Ventilator units", "nos"),
    "arch": ("Arch units", "nos"),
    "roofing": ("Roof finish", "sq ft"),
    "electrical": ("Electrical allowance", "sq ft"),
    "plumbing": ("Plumbing allowance", "sq ft"),
    "labor_excavation": ("Excavation labour", "cu ft"),
    "labor_pcc": ("PCC labour", "cu ft"),
    "labor_footing_concrete": ("Footing concrete labour", "cu ft"),
    "labor_slab_concrete": ("Slab concrete labour", "cu ft"),
    "labor_masonry": ("Masonry labour", "nos"),
    "labor_plaster": ("Plaster labour", "sq ft"),
    "labor_flooring": ("Flooring labour", "sq ft"),
    "labor_paint": ("Painting labour", "sq ft"),
    "labor_door": ("Door installation labour", "nos"),
    "labor_window": ("Window installation labour", "nos"),
    "labor_ventilator": ("Ventilator installation labour", "nos"),
    "labor_arch": ("Arch installation labour", "nos"),
    "labor_roofing": ("Roofing labour", "sq ft"),
    "labor_electrical": ("Electrical labour allowance", "sq ft"),
    "labor_plumbing": ("Plumbing labour allowance", "sq ft"),
}

LABOR_FOR_QUANTITY = {
    "excavation": "labor_excavation",
    "pcc": "labor_pcc",
    "footing_concrete": "labor_footing_concrete",
    "slab_concrete": "labor_slab_concrete",
    "bricks": "labor_masonry",
    "plaster": "labor_plaster",
    "flooring": "labor_flooring",
    "paint": "labor_paint",
    "door": "labor_door",
    "window": "labor_window",
    "ventilator": "labor_ventilator",
    "arch": "labor_arch",
    "roofing": "labor_roofing",
    "electrical": "labor_electrical",
    "plumbing": "labor_plumbing",
}

OPEN_QUANTITY_KEYS = {"lawn", "ots_duct", "balcony", "open_terrace", "open_parking"}

STAGE_SPECS = [
    ("stage_1", "Site Preparation & Earthwork", {"excavation"}),
    ("stage_2", "Foundation & PCC / Footings", {"pcc", "footing_concrete"}),
    ("stage_3", "Brick & Block Masonry", {"bricks"}),
    ("stage_4", "RCC Slabs, Steel & Concrete", {"slab_concrete", "steel", "cement", "sand", "aggregate"}),
    ("stage_5", "Plastering & Finishes", {"plaster", "paint"}),
    ("stage_6", "Flooring & Tiling", {"flooring"}),
    ("stage_7", "Doors, Windows & Joinery", {"door", "window", "ventilator", "arch"}),
    ("stage_8", "Roofing, Electrical & Plumbing", {"roofing", "electrical", "plumbing"}),
]


def _round(value: float, digits: int = 2) -> float:
    result = round(float(value) + 0.0, digits)
    return 0.0 if result == 0 else result


def _polygon_area(points: Sequence[Sequence[float]]) -> float:
    if len(points) < 3:
        raise ValueError("Polygon must contain at least three vertices.")
    vertices = [(float(point[0]), float(point[1])) for point in points]
    polygon = Polygon(vertices)
    if not polygon.is_valid or polygon.geom_type != "Polygon":
        raise ValueError("Invalid room, slab, roof, or site polygon.")
    return float(polygon.area)


def _resolve_assumptions(assumptions: Optional[Any]) -> M7Assumptions:
    if assumptions is None:
        return M7Assumptions()
    if isinstance(assumptions, M7Assumptions):
        return assumptions
    return M7Assumptions.model_validate(assumptions)


def _resolve_rate_profile(rate_profile: Optional[Any], rate_profile_id: Optional[str] = None) -> RateProfile:
    if rate_profile is None:
        key = rate_profile_id or "pakistan_user_provided_v1"
        if key not in DEFAULT_RATE_PROFILES:
            raise ValueError(f"Unknown rate profile '{key}'.")
        return copy.deepcopy(DEFAULT_RATE_PROFILES[key])
    if isinstance(rate_profile, str):
        if rate_profile not in DEFAULT_RATE_PROFILES:
            raise ValueError(f"Unknown rate profile '{rate_profile}'.")
        return copy.deepcopy(DEFAULT_RATE_PROFILES[rate_profile])
    if isinstance(rate_profile, RateProfile):
        return copy.deepcopy(rate_profile)
    return RateProfile.model_validate(rate_profile)


def _validate_cbm(cbm: CanonicalBuildingModel) -> None:
    errors = CBMAdapter.validate_cbm(cbm)
    if errors:
        raise ValueError("Invalid CBM: " + "; ".join(errors))


def _assumption_notes(assumptions: M7Assumptions, profile: RateProfile) -> List[str]:
    return [
        f"Foundation excavation depth assumed at {assumptions.foundation_depth_ft} ft; not engineer-approved.",
        f"Footing width estimated as wall thickness x {assumptions.foundation_width_factor}; structural design not provided.",
        f"PCC layer thickness assumed at {assumptions.pcc_thickness_ft} ft.",
        f"Floor slab thickness uses CBM slab thickness or {assumptions.default_slab_thickness_ft} ft when slab geometry is absent.",
        (
            "Concrete material quantities use a visible "
            f"{assumptions.concrete_mix_cement_ratio}:{assumptions.concrete_mix_sand_ratio}:"
            f"{assumptions.concrete_mix_aggregate_ratio} volumetric mix assumption."
        ),
        f"One cement bag is treated as {assumptions.cement_bag_volume_cft} cu ft.",
        (
            "Brick size assumed as "
            f"{assumptions.brick_length_ft} x {assumptions.brick_width_ft} x {assumptions.brick_height_ft} ft "
            f"with {assumptions.brick_wastage_pct}% wastage."
        ),
        f"Flooring and roofing wastage allowances are {assumptions.flooring_wastage_pct}% and {assumptions.roofing_wastage_pct}%.",
        f"Steel quantity uses {assumptions.steel_kg_per_cu_ft_concrete} kg per cu ft of concrete as a preliminary assumption, not structural reinforcement design.",
        f"Plaster is applied to {assumptions.plaster_faces} wall face(s) at {assumptions.plaster_thickness_ft} ft thickness.",
        f"Electrical allowance is {assumptions.electrical_allowance_per_sqft} per sq ft and plumbing allowance is {assumptions.plumbing_allowance_per_sqft} per sq ft.",
        f"Currency conversion uses {assumptions.usd_conversion_rate} PKR per USD.",
        f"Rate profile '{profile.profile_id}' uses {profile.rate_source}; effective date {profile.effective_date}.",
    ]


def _opening_deduction_area(opening: Any, wall: Any) -> float:
    available_height = max(0.0, float(wall.height) - float(opening.sill_height))
    height = min(float(opening.height), available_height)
    return max(0.0, float(opening.width) * height)


def _merged_opening_spans(wall: Any, openings: Sequence[Any]) -> List[Dict[str, Any]]:
    length = _wall_length(wall)
    spans = []
    for opening in openings:
        if opening.wall_id != wall.id:
            continue
        start = max(0.0, float(opening.offset_from_start))
        end = min(length, start + float(opening.width))
        if end <= start:
            continue
        spans.append(
            {
                "start": start,
                "end": end,
                "height": _opening_deduction_area(opening, wall) / max(end - start, 1e-12),
                "ids": [opening.id],
            }
        )
    spans.sort(key=lambda item: (item["start"], item["end"]))
    merged: List[Dict[str, Any]] = []
    for span in spans:
        if merged and span["start"] <= merged[-1]["end"] + 1e-9:
            current = merged[-1]
            current["end"] = max(current["end"], span["end"])
            current["height"] = max(current["height"], span["height"])
            for opening_id in span["ids"]:
                if opening_id not in current["ids"]:
                    current["ids"].append(opening_id)
        else:
            merged.append(copy.deepcopy(span))
    return merged


def _geometry_summary(cbm: CanonicalBuildingModel, assumptions: M7Assumptions) -> Dict[str, Any]:
    warnings: List[str] = []
    site_area = float(cbm.site.total_area_sqft or cbm.site.plot_width * cbm.site.plot_length)

    room_areas: List[Dict[str, Any]] = []
    covered_area = 0.0
    for room in cbm.rooms:
        area = _polygon_area(room.polygon)
        room_areas.append(
            {
                "id": room.id,
                "level_id": room.level_id,
                "name": room.name,
                "room_type": room.room_type,
                "area_sqft": _round(area),
                "declared_area_sqft": _round(room.area_sqft),
            }
        )
        if abs(area - float(room.area_sqft)) > max(1.0, area * 0.01):
            warnings.append(
                f"Room '{room.id}' declared area {room.area_sqft} sq ft differs from polygon area {_round(area)} sq ft; polygon area was used."
            )
        if room.room_type not in OPEN_QUANTITY_KEYS:
            covered_area += area

    level_map = {level.level_id: level for level in cbm.levels}
    slab_metrics: List[Dict[str, Any]] = []
    slab_area = 0.0
    slab_volume = 0.0
    for slab in cbm.slabs:
        area = _polygon_area(slab.polygon)
        thickness = float(slab.thickness)
        slab_area += area
        slab_volume += area * thickness
        slab_metrics.append(
            {
                "id": slab.id,
                "level_id": slab.level_id,
                "area_sqft": _round(area),
                "thickness_ft": _round(thickness, 4),
                "volume_cu_ft": _round(area * thickness, 4),
            }
        )

    if not cbm.slabs:
        level_thickness = (
            float(next(iter(cbm.levels)).slab_thickness)
            if cbm.levels
            else assumptions.default_slab_thickness_ft
        )
        slab_area = covered_area
        slab_volume = covered_area * level_thickness
        warnings.append(
            "No canonical slabs were provided; slab concrete was derived from room polygon area using a visible thickness assumption."
        )
        slab_metrics.append(
            {
                "id": None,
                "level_id": None,
                "area_sqft": _round(slab_area),
                "thickness_ft": _round(level_thickness, 4),
                "volume_cu_ft": _round(slab_volume, 4),
                "source": "assumed_from_room_polygons",
            }
        )

    walls = _deduplicate_walls(cbm.walls)
    openings_by_wall: Dict[str, List[Any]] = {}
    for opening in cbm.openings:
        openings_by_wall.setdefault(opening.wall_id, []).append(opening)

    wall_metrics: List[Dict[str, Any]] = []
    foundation_volume = 0.0
    masonry_volume = 0.0
    wall_face_area = 0.0
    plaster_area = 0.0
    paint_area = 0.0
    opening_deduction = 0.0

    for wall in walls:
        length = _wall_length(wall)
        thickness = float(wall.thickness)
        height = float(wall.height)
        level = level_map.get(wall.level_id)
        if level and abs(float(level.height) - height) > 1e-6:
            warnings.append(
                f"Wall '{wall.id}' height {height} ft differs from level '{wall.level_id}' height {level.height} ft; wall height was used."
            )
        spans = _merged_opening_spans(wall, openings_by_wall.get(wall.id, []))
        solid_length = _solid_intervals(wall, openings_by_wall.get(wall.id, []))
        net_length = sum(end - start for start, end in solid_length)
        deduction = sum((span["end"] - span["start"]) * span["height"] for span in spans)
        gross_face_area = length * height
        net_face_area = max(0.0, gross_face_area - deduction)
        footing_volume = length * thickness * assumptions.foundation_width_factor * assumptions.foundation_depth_ft
        wall_volume = net_face_area * thickness
        foundation_volume += footing_volume
        masonry_volume += wall_volume
        wall_face_area += net_face_area
        plaster_area += net_face_area * assumptions.plaster_faces
        paint_area += net_face_area * assumptions.plaster_faces
        opening_deduction += deduction
        wall_metrics.append(
            {
                "id": wall.id,
                "level_id": wall.level_id,
                "length_ft": _round(length, 4),
                "thickness_ft": _round(thickness, 4),
                "height_ft": _round(height, 4),
                "net_length_ft": _round(net_length, 4),
                "gross_face_area_sqft": _round(gross_face_area, 4),
                "opening_deduction_sqft": _round(deduction, 4),
                "net_face_area_sqft": _round(net_face_area, 4),
                "masonry_volume_cu_ft": _round(wall_volume, 4),
                "source_opening_ids": sorted({opening_id for span in spans for opening_id in span["ids"]}),
            }
        )

    if not cbm.walls:
        warnings.append("No canonical walls were provided; excavation, masonry, plaster, and paint wall quantities were not fabricated from floor area.")

    opening_counts = dict(sorted(Counter(opening.opening_type for opening in cbm.openings).items()))
    if not cbm.openings:
        warnings.append("No canonical openings were provided; door and window counts are zero, not area-derived guesses.")

    roof = cbm.roof
    roof_area = 0.0
    roof_source = "not_provided"
    roof_source_ids: List[str] = []
    if roof and roof.polygon:
        roof_area = _polygon_area(roof.polygon)
        roof_source = "cbm.roof.polygon"
        roof_source_ids = [roof.id]
    elif roof and roof.dimensions.get("width") and roof.dimensions.get("length"):
        roof_area = float(roof.dimensions["width"]) * float(roof.dimensions["length"])
        roof_source = "cbm.roof.dimensions"
        roof_source_ids = [roof.id]
        warnings.append("Roof footprint was derived from CBM roof dimensions rather than a polygon.")
    else:
        top_slabs = [item for item in slab_metrics if item["level_id"] and item.get("source") != "assumed_from_room_polygons"]
        if top_slabs:
            highest_level = max((level.index, level.level_id) for level in cbm.levels) if cbm.levels else None
            if highest_level:
                matching = [item for item in top_slabs if item["level_id"] == highest_level[1]]
                if matching:
                    roof_area = sum(item["area_sqft"] for item in matching)
                    roof_source = "assumed_from_top_level_slab"
                    roof_source_ids = [item["id"] for item in matching if item["id"]]
                    warnings.append("Roof footprint was assumed from the top-level slab; roof construction details were not provided.")
        if roof_source == "not_provided" and covered_area > 0:
            roof_area = covered_area
            roof_source = "assumed_from_room_polygons"
            warnings.append("Roof footprint was assumed from room polygon area; roof construction details were not provided.")

    pcc_volume = foundation_volume / max(assumptions.foundation_depth_ft, 1e-9) * assumptions.pcc_thickness_ft
    footing_concrete_volume = foundation_volume
    concrete_volume = slab_volume + footing_concrete_volume
    cement_concrete_volume = concrete_volume
    mix_total = (
        assumptions.concrete_mix_cement_ratio
        + assumptions.concrete_mix_sand_ratio
        + assumptions.concrete_mix_aggregate_ratio
    )
    cement_bags = cement_concrete_volume * assumptions.concrete_mix_cement_ratio / mix_total / assumptions.cement_bag_volume_cft
    sand_cft = cement_concrete_volume * assumptions.concrete_mix_sand_ratio / mix_total
    aggregate_cft = cement_concrete_volume * assumptions.concrete_mix_aggregate_ratio / mix_total
    brick_volume = assumptions.brick_length_ft * assumptions.brick_width_ft * assumptions.brick_height_ft
    bricks_count = masonry_volume / brick_volume * (1.0 + assumptions.brick_wastage_pct / 100.0)
    steel_kg = concrete_volume * assumptions.steel_kg_per_cu_ft_concrete

    if not cbm.levels:
        warnings.append("No canonical levels were provided; floor elevation context is missing.")

    return {
        "site_area_sqft": _round(site_area),
        "covered_area_sqft": _round(covered_area),
        "open_area_sqft": _round(max(0.0, site_area * max(1, len(cbm.levels)) - covered_area)),
        "floor_area_sqft": _round(sum(item["area_sqft"] for item in room_areas)),
        "room_areas": room_areas,
        "slab_area_sqft": _round(slab_area),
        "slab_volume_cu_ft": _round(slab_volume, 4),
        "slabs": slab_metrics,
        "wall_count": len(walls),
        "wall_metrics": wall_metrics,
        "wall_net_face_area_sqft": _round(wall_face_area),
        "opening_deduction_sqft": _round(opening_deduction),
        "opening_counts": opening_counts,
        "foundation_volume_cu_ft": _round(foundation_volume, 4),
        "pcc_volume_cu_ft": _round(pcc_volume, 4),
        "footing_concrete_volume_cu_ft": _round(footing_concrete_volume, 4),
        "masonry_volume_cu_ft": _round(masonry_volume, 4),
        "plaster_area_sqft": _round(plaster_area),
        "paint_area_sqft": _round(paint_area),
        "roof_area_sqft": _round(roof_area),
        "roof_source": roof_source,
        "roof_source_entity_ids": roof_source_ids,
        "concrete_volume_cu_ft": _round(concrete_volume, 4),
        "cement_bags": _round(cement_bags, 4),
        "sand_cft": _round(sand_cft, 4),
        "aggregate_cft": _round(aggregate_cft, 4),
        "bricks_count": _round(bricks_count, 4),
        "steel_kg": _round(steel_kg, 4),
        "warnings": warnings,
    }


def _line(
    key: str,
    description: str,
    category: str,
    quantity: float,
    unit: str,
    source: str,
    formula: str,
    source_entity_ids: Iterable[str],
    assumption_keys: Iterable[str],
    rate_key: str,
) -> Dict[str, Any]:
    return {
        "key": key,
        "description": description,
        "category": category,
        "quantity": _round(quantity, 4) if unit != "nos" else int(round(quantity)),
        "unit": unit,
        "quantity_source": source,
        "formula": formula,
        "source_entity_ids": sorted(set(source_entity_ids)),
        "assumption_keys": sorted(set(assumption_keys)),
        "rate_key": rate_key,
    }


def generate_quantities(cbm: CanonicalBuildingModel, assumptions: Optional[Any] = None) -> Dict[str, Any]:
    _validate_cbm(cbm)
    resolved = _resolve_assumptions(assumptions)
    summary = _geometry_summary(cbm, resolved)
    if summary["covered_area_sqft"] <= 0 and summary["slab_area_sqft"] <= 0:
        raise ValueError("Cannot calculate a defensible BOQ: CBM has no room polygons or slab geometry.")

    all_wall_ids = [item["id"] for item in summary["wall_metrics"] if item["id"]]
    all_slab_ids = [item["id"] for item in summary["slabs"] if item["id"]]
    all_room_ids = [item["id"] for item in summary["room_areas"]]
    opening_ids = sorted({opening.id for opening in cbm.openings})

    items: List[Dict[str, Any]] = [
        _line(
            "excavation",
            "Foundation excavation",
            "excavation",
            summary["foundation_volume_cu_ft"],
            "cu ft",
            "derived" if all_wall_ids else "not_provided",
            "sum(deduped wall length x wall thickness x footing width factor x foundation depth)",
            all_wall_ids,
            ["foundation_depth_ft", "foundation_width_factor"],
            "excavation",
        ),
        _line(
            "pcc",
            "Plain cement concrete under foundation",
            "concrete",
            summary["pcc_volume_cu_ft"],
            "cu ft",
            "derived" if all_wall_ids else "not_provided",
            "foundation footprint area x PCC thickness",
            all_wall_ids,
            ["pcc_thickness_ft"],
            "pcc",
        ),
        _line(
            "footing_concrete",
            "Footing and tie-beam concrete",
            "concrete",
            summary["footing_concrete_volume_cu_ft"],
            "cu ft",
            "derived" if all_wall_ids else "not_provided",
            "sum(deduped wall length x wall thickness x footing width factor x foundation depth)",
            all_wall_ids,
            ["foundation_width_factor", "foundation_depth_ft"],
            "footing_concrete",
        ),
        _line(
            "slab_concrete",
            "Floor slab concrete",
            "concrete",
            summary["slab_volume_cu_ft"],
            "cu ft",
            "measured" if cbm.slabs else "assumed",
            "sum(canonical slab polygon area x slab thickness) or room area x assumed thickness",
            all_slab_ids or all_room_ids,
            ["default_slab_thickness_ft"],
            "slab_concrete",
        ),
        _line(
            "steel",
            "Reinforcing steel allowance",
            "steel",
            summary["steel_kg"],
            "kg",
            "assumed",
            "(slab concrete volume + footing concrete volume) x steel kg per cu ft",
            all_slab_ids + all_wall_ids,
            ["steel_kg_per_cu_ft_concrete"],
            "steel",
        ),
        _line(
            "bricks",
            "Brick masonry units",
            "masonry",
            summary["bricks_count"],
            "nos",
            "derived" if cbm.walls else "not_provided",
            "net wall volume / brick volume x (1 + brick wastage)",
            all_wall_ids + opening_ids,
            ["brick_length_ft", "brick_width_ft", "brick_height_ft", "brick_wastage_pct"],
            "bricks",
        ),
        _line(
            "cement",
            "Cement for concrete",
            "cement",
            summary["cement_bags"],
            "bags",
            "derived",
            "concrete volume x cement mix share / cement bag volume",
            all_slab_ids + all_wall_ids,
            ["concrete_mix_cement_ratio", "concrete_mix_sand_ratio", "concrete_mix_aggregate_ratio", "cement_bag_volume_cft"],
            "cement",
        ),
        _line(
            "sand",
            "Sand for concrete",
            "sand",
            summary["sand_cft"],
            "cu ft",
            "derived",
            "concrete volume x sand mix share",
            all_slab_ids + all_wall_ids,
            ["concrete_mix_cement_ratio", "concrete_mix_sand_ratio", "concrete_mix_aggregate_ratio"],
            "sand",
        ),
        _line(
            "aggregate",
            "Aggregate / crush for concrete",
            "aggregate",
            summary["aggregate_cft"],
            "cu ft",
            "derived",
            "concrete volume x aggregate mix share",
            all_slab_ids + all_wall_ids,
            ["concrete_mix_cement_ratio", "concrete_mix_sand_ratio", "concrete_mix_aggregate_ratio"],
            "aggregate",
        ),
        _line(
            "plaster",
            "Wall and ceiling plaster",
            "plaster",
            summary["plaster_area_sqft"],
            "sq ft",
            "derived" if cbm.walls else "not_provided",
            "net wall face area x plaster faces",
            all_wall_ids + opening_ids,
            ["plaster_faces", "plaster_thickness_ft"],
            "plaster",
        ),
        _line(
            "flooring",
            "Floor finish",
            "flooring",
            summary["covered_area_sqft"] * (1.0 + resolved.flooring_wastage_pct / 100.0),
            "sq ft",
            "measured" if cbm.rooms else "not_provided",
            "sum(non-open room polygon areas) x (1 + flooring wastage)",
            all_room_ids,
            ["flooring_wastage_pct"],
            "flooring",
        ),
        _line(
            "paint",
            "Wall and ceiling paint",
            "paint",
            summary["paint_area_sqft"],
            "sq ft",
            "derived" if cbm.walls else "not_provided",
            "net wall face area x painted faces",
            all_wall_ids + opening_ids,
            ["plaster_faces"],
            "paint",
        ),
    ]

    opening_type_labels = {
        "door": ("door", "Door units", "doors"),
        "window": ("window", "Window units", "windows"),
        "ventilator": ("ventilator", "Ventilator units", "ventilator"),
        "arch": ("arch", "Arch units", "arch"),
    }
    for opening_type in ("door", "window", "ventilator", "arch"):
        key, description, category = opening_type_labels[opening_type]
        matching_ids = [opening.id for opening in cbm.openings if opening.opening_type == opening_type]
        items.append(
            _line(
                key,
                description,
                category,
                len(matching_ids),
                "nos",
                "measured" if matching_ids else "not_provided",
                f"count(cbm.openings where opening_type='{opening_type}')",
                matching_ids,
                [],
                key,
            )
        )

    items.extend(
        [
            _line(
                "roofing",
                "Roof finish",
                "roofing",
                summary["roof_area_sqft"] * (1.0 + resolved.roofing_wastage_pct / 100.0),
                "sq ft",
                "measured" if summary["roof_source"] == "cbm.roof.polygon" else "assumed",
                f"roof footprint from {summary['roof_source']} x (1 + roofing wastage)",
                summary["roof_source_entity_ids"],
                ["roofing_wastage_pct"],
                "roofing",
            ),
            _line(
                "electrical",
                "Electrical allowance",
                "electrical",
                summary["covered_area_sqft"],
                "sq ft",
                "assumed",
                "covered area x electrical allowance per sq ft",
                all_room_ids,
                ["electrical_allowance_per_sqft"],
                "electrical",
            ),
            _line(
                "plumbing",
                "Plumbing allowance",
                "plumbing",
                summary["covered_area_sqft"],
                "sq ft",
                "assumed",
                "covered area x plumbing allowance per sq ft",
                all_room_ids,
                ["plumbing_allowance_per_sqft"],
                "plumbing",
            ),
        ]
    )

    ordering = {key: index for index, key in enumerate(CATEGORY_ORDER)}
    items.sort(key=lambda item: (ordering.get(item["category"], 999), item["key"]))
    fingerprint = _fingerprint(cbm)
    return {
        "schema": QUANTITY_SCHEMA_VERSION,
        "estimator_version": ESTIMATOR_VERSION,
        "cbm_fingerprint": fingerprint,
        "source_of_truth": "canonical_building_model",
        "geometry_summary": summary,
        "unit_conversions": {
            "cu_yd_to_cu_ft": 27.0,
            "ton_to_kg": 1000.0,
            "marla_to_sq_ft": 272.25,
            "cement_bag_volume_cft": resolved.cement_bag_volume_cft,
        },
        "line_items": items,
        "warnings": summary["warnings"],
        "validation_status": "preliminary" if summary["warnings"] else "geometry_complete",
    }


def _rate_rows(
    profile: RateProfile,
    manual_rate_overrides: Dict[str, float],
    used_keys: Iterable[str],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    rows: List[Dict[str, Any]] = []
    for key in sorted(set(used_keys)):
        description, unit = RATE_METADATA.get(key, (key, "unit"))
        overridden = key in manual_rate_overrides
        rate = float(manual_rate_overrides[key]) if overridden else profile.rates.get(key)
        missing = rate is None
        if missing:
            warnings.append(f"Rate for '{key}' is missing in profile '{profile.profile_id}'; subtotal was priced at zero.")
            rate = 0.0
        rows.append(
            {
                "rate_key": key,
                "description": description,
                "unit": unit,
                "rate": _round(rate, 4),
                "currency": profile.currency,
                "effective_date": profile.effective_date,
                "source": "manual_rate_override" if overridden else profile.rate_source,
                "user_overridden": overridden,
                "missing_rate": missing,
            }
        )
    return rows, warnings


def _priced_item(item: Dict[str, Any], rate_row: Dict[str, Any]) -> Dict[str, Any]:
    subtotal = float(item["quantity"]) * float(rate_row["rate"])
    return {
        "key": item["key"],
        "description": item["description"],
        "category": item["category"],
        "quantity": item["quantity"],
        "unit": item["unit"],
        "quantity_source": item["quantity_source"],
        "rate_key": item["rate_key"],
        "rate": rate_row["rate"],
        "currency": rate_row["currency"],
        "subtotal": _round(subtotal),
        "source_entity_ids": item["source_entity_ids"],
        "formula": item["formula"],
        "assumption_keys": item["assumption_keys"],
        "rate_source": rate_row["source"],
        "missing_rate": rate_row["missing_rate"],
    }


def _legacy_alias(estimate: Dict[str, Any]) -> Dict[str, Any]:
    summary = estimate["geometry_summary"]
    by_key = {item["key"]: item for item in estimate["priced_items"]}
    steel_kg = summary["steel_kg"]
    profile_metadata = estimate["rate_profile"].get("metadata") or {}
    legacy_rate = float(profile_metadata.get("legacy_rate_per_sqft_pkr", 3200.0))
    return {
        "total_plot_sqft": summary["site_area_sqft"],
        "covered_area_sqft": summary["covered_area_sqft"],
        "open_area_sqft": summary["open_area_sqft"],
        "bricks_count": int(by_key.get("bricks", {}).get("quantity", 0)),
        "cement_bags": int(by_key.get("cement", {}).get("quantity", 0)),
        "steel_tons": _round(steel_kg / 1000.0, 3),
        "sand_cft": _round(by_key.get("sand", {}).get("quantity", 0), 1),
        "crush_cft": _round(by_key.get("aggregate", {}).get("quantity", 0), 1),
        "estimated_cost_pkr": _round(estimate["totals"]["total_pkr"]),
        "estimated_cost_usd": _round(estimate["totals"]["total_usd"]),
        "rate_per_sqft_pkr": legacy_rate,
        "breakdown": {
            "canonical_estimate_schema": ESTIMATE_SCHEMA_VERSION,
            "estimator_version": ESTIMATOR_VERSION,
            "cbm_fingerprint": estimate["cbm_fingerprint"],
            "rate_profile_id": estimate["rate_profile"]["profile_id"],
            "material_subtotal": estimate["totals"]["material_subtotal"],
            "labour_subtotal": estimate["totals"]["labour_subtotal"],
            "other_subtotal": estimate["totals"]["other_subtotal"],
        },
    }


def _stages(priced_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grouped: Dict[str, List[Dict[str, Any]]] = {key: [] for key, _, _ in STAGE_SPECS}
    for item in priced_items:
        for stage_id, _, categories in STAGE_SPECS:
            if item["category"] in categories:
                grouped[stage_id].append(item)
                break
    stages = []
    for stage_id, name, _ in STAGE_SPECS:
        items = grouped[stage_id]
        stages.append(
            {
                "stage_id": stage_id,
                "name": name,
                "items": [
                    {
                        "item_no": f"{index}.1",
                        "description": item["description"],
                        "category": item["category"],
                        "quantity": item["quantity"],
                        "unit": item["unit"],
                        "unit_price_pkr": item["rate"] if item["currency"] == "PKR" else None,
                        "total_pkr": item["subtotal"] if item["currency"] == "PKR" else None,
                        "rate_key": item["rate_key"],
                        "notes": f"Quantity source: {item['quantity_source']}. Rate source: {item['rate_source']}.",
                    }
                    for index, item in enumerate(items, start=int(stage_id.split("_")[1]))
                ],
            }
        )
    return stages


def build_estimate(
    cbm: CanonicalBuildingModel,
    assumptions: Optional[Any] = None,
    rate_profile: Optional[Any] = None,
    rate_profile_id: Optional[str] = None,
    manual_rate_overrides: Optional[Dict[str, float]] = None,
    created_at: Optional[str] = None,
) -> Dict[str, Any]:
    resolved_assumptions = _resolve_assumptions(assumptions)
    profile = _resolve_rate_profile(rate_profile, rate_profile_id)
    overrides = {
        str(key): _round(float(value), 4)
        for key, value in (manual_rate_overrides or {}).items()
        if float(value) >= 0
    }
    quantities = generate_quantities(cbm, resolved_assumptions)
    summary = quantities["geometry_summary"]
    quantity_keys = [item["rate_key"] for item in quantities["line_items"]]
    labor_keys = [LABOR_FOR_QUANTITY[key] for key in quantity_keys if key in LABOR_FOR_QUANTITY]
    rate_rows, missing_rate_warnings = _rate_rows(profile, overrides, quantity_keys + labor_keys)
    rate_map = {row["rate_key"]: row for row in rate_rows}

    priced_items = [_priced_item(item, rate_map[item["rate_key"]]) for item in quantities["line_items"]]
    labour_items: List[Dict[str, Any]] = []
    for item in quantities["line_items"]:
        labor_key = LABOR_FOR_QUANTITY.get(item["key"])
        if not labor_key:
            continue
        labour_items.append(_priced_item(item, rate_map[labor_key]) | {"rate_key": labor_key, "description": RATE_METADATA[labor_key][0]})

    other_cost_items: List[Dict[str, Any]] = []
    material_subtotal = _round(sum(item["subtotal"] for item in priced_items))
    labour_subtotal = _round(sum(item["subtotal"] for item in labour_items))
    other_subtotal = _round(sum(item["subtotal"] for item in other_cost_items))
    total = _round(material_subtotal + labour_subtotal + other_subtotal)
    pkr_per_usd = resolved_assumptions.usd_conversion_rate
    if profile.currency == "PKR":
        total_pkr = total
        total_usd = _round(total / pkr_per_usd)
    elif profile.currency == "USD":
        total_usd = total
        total_pkr = _round(total * pkr_per_usd)
    else:
        raise ValueError(f"Unsupported rate profile currency '{profile.currency}'.")

    warnings = list(quantities["warnings"]) + missing_rate_warnings
    if not profile.metadata.get("market_verified", False):
        warnings.append(f"Rate profile '{profile.profile_id}' is user-provided and not market verified.")

    estimate: Dict[str, Any] = {
        "schema": ESTIMATE_SCHEMA_VERSION,
        "estimator_version": ESTIMATOR_VERSION,
        "status": "preliminary",
        "project_id": cbm.project_id,
        "title": cbm.title,
        "source_of_truth": "canonical_building_model",
        "cbm_fingerprint": quantities["cbm_fingerprint"],
        "cbm_schema_version": cbm.schema_version,
        "currency": profile.currency,
        "created_at": created_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "validation": {
            "status": quantities["validation_status"],
            "errors": [],
            "warnings": warnings,
            "preliminary": True,
            "engineer_approved": False,
        },
        "quantities": quantities,
        "geometry_summary": summary,
        "assumption_values": resolved_assumptions.model_dump(mode="json"),
        "assumptions": _assumption_notes(resolved_assumptions, profile),
        "rate_profile": profile.model_dump(mode="json"),
        "manual_rate_overrides": overrides,
        "rate_table": rate_rows,
        "priced_items": priced_items,
        "labour_items": labour_items,
        "other_cost_items": other_cost_items,
        "totals": {
            "currency": profile.currency,
            "material_subtotal": material_subtotal,
            "labour_subtotal": labour_subtotal,
            "other_subtotal": other_subtotal,
            "total": total,
            "total_pkr": total_pkr,
            "total_usd": total_usd,
            "pkr_per_usd_assumption": pkr_per_usd,
            "rate_profile_source": profile.rate_source,
            "effective_date": profile.effective_date,
        },
        "warnings": warnings,
        "missing_inputs": warnings,
    }
    estimate["material_estimate"] = _legacy_alias(estimate)
    estimate["stages"] = _stages(priced_items)
    estimate["estimated_total_pkr"] = total_pkr
    estimate["estimated_total_usd"] = total_usd
    estimate["material_subtotal_pkr"] = _round(
        sum(item["subtotal"] for item in priced_items if item["currency"] == "PKR")
    )
    estimate["labor_subtotal_pkr"] = _round(
        sum(item["subtotal"] for item in labour_items if item["currency"] == "PKR")
    )
    estimate["plumbing_electrical_pkr"] = _round(
        sum(
            item["subtotal"]
            for item in priced_items
            if item["key"] in {"electrical", "plumbing"} and item["currency"] == "PKR"
        )
    )
    estimate["total_covered_area_sqft"] = summary["covered_area_sqft"]
    estimate["total_plot_area_sqft"] = summary["site_area_sqft"]
    estimate["rate_per_sqft_pkr"] = estimate["material_estimate"]["rate_per_sqft_pkr"]
    estimate["wastage_percentage"] = resolved_assumptions.brick_wastage_pct
    return estimate


def generate_boq(
    cbm: CanonicalBuildingModel,
    rate_per_sqft: float = 3200.0,
    wastage_pct: float = 5.0,
) -> Dict[str, Any]:
    assumptions = M7Assumptions(brick_wastage_pct=wastage_pct, flooring_wastage_pct=wastage_pct)
    profile = copy.deepcopy(DEFAULT_RATE_PROFILES["pakistan_user_provided_v1"])
    profile.metadata["legacy_rate_per_sqft_pkr"] = float(rate_per_sqft)
    return build_estimate(cbm, assumptions=assumptions, rate_profile=profile)


def build_snapshot(estimate: Dict[str, Any], source_project_id: str) -> Dict[str, Any]:
    fingerprint = estimate["cbm_fingerprint"]
    profile_id = estimate["rate_profile"]["profile_id"]
    snapshot_id = f"boq_{fingerprint[:12]}_{profile_id}_{estimate['created_at'].replace(':', '').replace('-', '')}"
    return {
        "snapshot_id": snapshot_id,
        "estimator_version": estimate["estimator_version"],
        "created_at": estimate["created_at"],
        "source_project_id": source_project_id,
        "source_cbm_project_id": estimate["project_id"],
        "cbm_fingerprint": fingerprint,
        "cbm_schema_version": estimate["cbm_schema_version"],
        "validation_status": estimate["validation"]["status"],
        "quantity_schema": estimate["quantities"]["schema"],
        "quantities": copy.deepcopy(estimate["quantities"]),
        "assumptions": copy.deepcopy(estimate["assumption_values"]),
        "rate_profile": copy.deepcopy(estimate["rate_profile"]),
        "manual_rate_overrides": copy.deepcopy(estimate["manual_rate_overrides"]),
        "rate_table": copy.deepcopy(estimate["rate_table"]),
        "priced_items": copy.deepcopy(estimate["priced_items"]),
        "labour_items": copy.deepcopy(estimate["labour_items"]),
        "other_cost_items": copy.deepcopy(estimate["other_cost_items"]),
        "totals": copy.deepcopy(estimate["totals"]),
        "legacy_material_estimate": copy.deepcopy(estimate["material_estimate"]),
    }


def render_estimate(estimate: Dict[str, Any], export_format: str) -> Tuple[bytes, str]:
    normalized = export_format.lower()
    if normalized not in {"json", "csv"}:
        raise ValueError("Supported estimate formats are json and csv.")
    if normalized == "json":
        return json.dumps(estimate, indent=2, sort_keys=True).encode("utf-8"), "application/json"

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["NAKSHA AI GEOMETRY-BASED BOQ"])
    writer.writerow(["schema", estimate["schema"]])
    writer.writerow(["estimator_version", estimate["estimator_version"]])
    writer.writerow(["project_id", estimate["project_id"]])
    writer.writerow(["cbm_fingerprint", estimate["cbm_fingerprint"]])
    writer.writerow(["rate_profile_id", estimate["rate_profile"]["profile_id"]])
    writer.writerow(["currency", estimate["totals"]["currency"]])
    writer.writerow(["created_at", estimate["created_at"]])
    writer.writerow([])
    writer.writerow(["item", "description", "category", "quantity", "unit", "quantity_source", "rate", "rate_key", "subtotal", "rate_source", "source_entity_ids"])
    for item in estimate["priced_items"] + estimate["labour_items"]:
        writer.writerow(
            [
                item["key"],
                item["description"],
                item["category"],
                item["quantity"],
                item["unit"],
                item["quantity_source"],
                item["rate"],
                item["rate_key"],
                item["subtotal"],
                item["rate_source"],
                "|".join(item["source_entity_ids"]),
            ]
        )
    writer.writerow([])
    writer.writerow(["total_type", "amount"])
    for key in ("material_subtotal", "labour_subtotal", "other_subtotal", "total", "total_pkr", "total_usd"):
        writer.writerow([key, estimate["totals"][key]])
    writer.writerow([])
    writer.writerow(["assumption"])
    for note in estimate["assumptions"]:
        writer.writerow([note])
    writer.writerow([])
    writer.writerow(["warning"])
    for warning in estimate["warnings"]:
        writer.writerow([warning])
    return buffer.getvalue().encode("utf-8"), "text/csv"


class BOQService:
    @staticmethod
    def generate_quantities(cbm: CanonicalBuildingModel, assumptions: Optional[Any] = None) -> Dict[str, Any]:
        return generate_quantities(cbm, assumptions)

    @staticmethod
    def build_estimate(
        cbm: CanonicalBuildingModel,
        assumptions: Optional[Any] = None,
        rate_profile: Optional[Any] = None,
        rate_profile_id: Optional[str] = None,
        manual_rate_overrides: Optional[Dict[str, float]] = None,
        created_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        return build_estimate(
            cbm,
            assumptions=assumptions,
            rate_profile=rate_profile,
            rate_profile_id=rate_profile_id,
            manual_rate_overrides=manual_rate_overrides,
            created_at=created_at,
        )

    @staticmethod
    def generate_boq(cbm: CanonicalBuildingModel, rate_per_sqft: float = 3200.0, wastage_pct: float = 5.0) -> Dict[str, Any]:
        return generate_boq(cbm, rate_per_sqft=rate_per_sqft, wastage_pct=wastage_pct)

    @staticmethod
    def build_snapshot(estimate: Dict[str, Any], source_project_id: str) -> Dict[str, Any]:
        return build_snapshot(estimate, source_project_id)

    @staticmethod
    def render_estimate(estimate: Dict[str, Any], export_format: str) -> Tuple[bytes, str]:
        return render_estimate(estimate, export_format)
