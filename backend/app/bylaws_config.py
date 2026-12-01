from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.models.bylaw_schemas import BylawRule, JurisdictionRules

CONFIG_VERSION = "nakshai.bylaws.config.v1"
RULE_SET_VERSION = "nakshai.bylaws.rules.v1"
DEFAULT_JURISDICTION_ID = "pakistan_generic"

DEFAULT_SETBACKS: Dict[str, float] = {
    "front": 5.0,
    "rear": 5.0,
    "left": 2.5,
    "right": 2.5,
}

SOURCE_REFERENCE = (
    "UNVERIFIED concept baseline inherited from the pre-M8 BylawsEngine PACKS; "
    "no authoritative government or authority source was inspected."
)
SOURCE_TYPE = "unverified_concept_baseline"
DOCUMENT_IDENTIFIER = "NAKSHA-INTERNAL-PRE-M8-BYLAWS-PACKS"
PROVENANCE = "user_configured_provisional"
M8_DISCLAIMER = (
    "Compliance assistance only. Results are provisional, are not official approval or professional "
    "certification, and must be verified with the relevant authority and a qualified professional."
)

RULE_IDS: Dict[str, str] = {
    "front_setback": "M8-SETBACK-FRONT",
    "rear_setback": "M8-SETBACK-REAR",
    "left_setback": "M8-SETBACK-LEFT",
    "right_setback": "M8-SETBACK-RIGHT",
    "coverage": "M8-COVERAGE-GROUND",
    "far": "M8-FAR-MAX",
    "height": "M8-HEIGHT-MAX",
    "storeys": "M8-STOREYS-MAX",
    "parking": "M8-PARKING-PROVISION",
    "ventilation": "M8-VENT-HABITABLE-OPENING",
    "stair_safety": "M8-SAFETY-STAIR",
    "room_door_safety": "M8-SAFETY-ROOM-DOOR",
}

CANONICAL_RULE_IDS: List[str] = list(RULE_IDS.values())

_LEGACY_CONCEPT_SETTINGS: Dict[str, Dict[str, Any]] = {
    "pakistan_generic": {
        "name": "Pakistan Generic Residential (Concept)",
        "front": 5.0,
        "rear": 5.0,
        "side": 3.0,
        "coverage": 75.0,
        "max_far": 2.0,
        "max_height_ft": 35.0,
        "max_storeys": 2,
        "parking": False,
        "notes": "Typical small-plot concept checks; verify local authority/DHA/LDA/CDA rules.",
    },
    "dha_lahore": {
        "name": "DHA Lahore (Concept)",
        "front": 5.0,
        "rear": 5.0,
        "side": 5.0,
        "coverage": 70.0,
        "max_far": 1.8,
        "max_height_ft": 38.0,
        "max_storeys": 2,
        "parking": True,
        "notes": "Concept-level. Actual DHA by-laws vary by phase/plot/category; verify current DHA Lahore regulations.",
    },
    "lda_lahore": {
        "name": "LDA / Punjab (Concept)",
        "front": 5.0,
        "rear": 5.0,
        "side": 5.0,
        "coverage": 72.0,
        "max_far": 2.0,
        "max_height_ft": 35.0,
        "max_storeys": 2,
        "parking": True,
        "notes": "Concept-level. Verify latest LDA/Punjab building regulations and approved plan conditions.",
    },
    "cda_islamabad": {
        "name": "CDA Islamabad (Concept)",
        "front": 10.0,
        "rear": 10.0,
        "side": 5.0,
        "coverage": 65.0,
        "max_far": 1.5,
        "max_height_ft": 32.0,
        "max_storeys": 2,
        "parking": True,
        "notes": "Concept-level. CDA rules vary by zone/plot size; verify current CDA by-laws.",
    },
    "sbca_karachi": {
        "name": "SBCA Karachi (Concept)",
        "front": 5.0,
        "rear": 5.0,
        "side": 3.0,
        "coverage": 70.0,
        "max_far": 2.2,
        "max_height_ft": 40.0,
        "max_storeys": 3,
        "parking": True,
        "notes": "Concept-level. Verify SBCA Karachi Building & Town Planning Regulations for plot category.",
    },
}


def default_setback(key: str) -> float:
    return float(DEFAULT_SETBACKS[key])


def legacy_pack_values(jurisdiction_id: str) -> Optional[Dict[str, Any]]:
    values = _LEGACY_CONCEPT_SETTINGS.get(jurisdiction_id)
    return dict(values) if values else None


def _rule(
    jurisdiction_id: str,
    key: str,
    category: str,
    title: str,
    requirement: str,
    value: Dict[str, Any],
    applies_when: Optional[Dict[str, Any]] = None,
    notes: str = "",
) -> BylawRule:
    return BylawRule(
        rule_id=RULE_IDS[key],
        jurisdiction_id=jurisdiction_id,
        category=category,
        title=title,
        requirement=requirement,
        value=value,
        applies_when=applies_when or {"project_category": "residential_concept"},
        source_reference=SOURCE_REFERENCE,
        source_type=SOURCE_TYPE,
        document_identifier=DOCUMENT_IDENTIFIER,
        source_url=None,
        effective_date=None,
        version=RULE_SET_VERSION,
        provenance=PROVENANCE,
        notes=notes or "Provisional rule value; not verified against an authoritative source.",
    )


def _rules_for(jurisdiction_id: str, settings: Dict[str, Any]) -> List[BylawRule]:
    return [
        _rule(jurisdiction_id, "front_setback", "setback", "Front setback", f">= {settings['front']} ft", {"minimum_ft": settings["front"]}),
        _rule(jurisdiction_id, "rear_setback", "setback", "Rear setback", f">= {settings['rear']} ft", {"minimum_ft": settings["rear"]}),
        _rule(jurisdiction_id, "left_setback", "setback", "Left side setback", f">= {settings['side']} ft", {"minimum_ft": settings["side"]}),
        _rule(jurisdiction_id, "right_setback", "setback", "Right side setback", f">= {settings['side']} ft", {"minimum_ft": settings["side"]}),
        _rule(jurisdiction_id, "coverage", "coverage", "Ground coverage", f"<= {settings['coverage']}%", {"maximum_percent": settings["coverage"]}),
        _rule(jurisdiction_id, "far", "far", "Floor area ratio", f"<= {settings['max_far']}", {"maximum_ratio": settings["max_far"]}),
        _rule(jurisdiction_id, "height", "height", "Maximum building height", f"<= {settings['max_height_ft']} ft", {"maximum_ft": settings["max_height_ft"]}),
        _rule(jurisdiction_id, "storeys", "floor_limits", "Maximum storeys", f"<= {settings['max_storeys']} storeys", {"maximum_storeys": settings["max_storeys"]}),
        _rule(
            jurisdiction_id,
            "parking",
            "parking",
            "Parking provision",
            "At least one explicit parking/garage area" if settings["parking"] else "No parking provision required by provisional baseline",
            {"required": settings["parking"]},
            applies_when={"parking_required": settings["parking"]},
        ),
        _rule(
            jurisdiction_id,
            "ventilation",
            "ventilation",
            "Habitable room ventilation",
            "Each countable habitable room has at least one window or ventilator opening",
            {"minimum_openings_per_habitable_room": 1},
            applies_when={"room_type": "habitable"},
        ),
        _rule(
            jurisdiction_id,
            "stair_safety",
            "safety",
            "Stair provision for multi-storey building",
            "At least one canonical stair flight when more than one storey is present",
            {"minimum_flights": 1},
            applies_when={"storeys_greater_than": 1},
        ),
        _rule(
            jurisdiction_id,
            "room_door_safety",
            "safety",
            "Habitable room door access",
            "Each countable habitable room has at least one door opening",
            {"minimum_doors_per_habitable_room": 1},
            applies_when={"room_type": "habitable"},
        ),
    ]


JURISDICTIONS: Dict[str, JurisdictionRules] = {
    jurisdiction_id: JurisdictionRules(
        jurisdiction_id=jurisdiction_id,
        display_name=settings["name"],
        supported=True,
        rule_set_version=RULE_SET_VERSION,
        source_reference=SOURCE_REFERENCE,
        source_type=SOURCE_TYPE,
        effective_date=None,
        provenance=PROVENANCE,
        rules=_rules_for(jurisdiction_id, settings),
        notes=settings["notes"],
    )
    for jurisdiction_id, settings in _LEGACY_CONCEPT_SETTINGS.items()
}


def get_jurisdiction(jurisdiction_id: str) -> Optional[JurisdictionRules]:
    return JURISDICTIONS.get(jurisdiction_id)


def jurisdiction_ids() -> List[str]:
    return list(JURISDICTIONS.keys())
