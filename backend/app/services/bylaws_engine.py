from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.bylaws_config import (
    CANONICAL_RULE_IDS,
    CONFIG_VERSION,
    DEFAULT_JURISDICTION_ID,
    JURISDICTIONS,
    M8_DISCLAIMER,
    RULE_IDS,
    get_jurisdiction,
    jurisdiction_ids,
    legacy_pack_values,
)
from app.models.bylaw_schemas import BylawRule, ComplianceResult, ComplianceReport
from app.models.cbm_schemas import CanonicalBuildingModel, RoomPolygon
from app.models.schemas import BylawsCheck, BylawsReport, FloorPlan

GROUND_EXCLUDED_TYPES = {"lawn", "ots_duct", "balcony"}
FAR_EXCLUDED_TYPES = {"lawn", "ots_duct"}
HABITABLE_EXCLUDED_TYPES = {
    "lawn",
    "ots_duct",
    "balcony",
    "parking",
    "garage",
    "staircase",
    "corridor",
    "store",
    "utility",
}

PACKS: Dict[str, Dict[str, Any]] = {
    jurisdiction_id: legacy_pack_values(jurisdiction_id) or {}
    for jurisdiction_id in jurisdiction_ids()
}


def _status_for_limit(actual: float, limit: float, tolerance: float, failure_status: str = "FAIL") -> str:
    return "PASS" if actual <= limit + tolerance else failure_status


def _status_for_minimum(actual: float, minimum: float, tolerance: float, failure_status: str = "WARNING") -> str:
    return "PASS" if actual >= minimum - tolerance else failure_status


def _room_extents(cbm: CanonicalBuildingModel) -> Optional[Tuple[float, float, float, float]]:
    if not cbm.rooms:
        return None
    points = [point for room in cbm.rooms for point in room.polygon]
    if not points:
        return None
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def _wall_to_room_ids(cbm: CanonicalBuildingModel) -> Dict[str, set]:
    mapping: Dict[str, set] = {}
    for wall in cbm.walls:
        room_ids = set()
        if wall.owner_room_id:
            room_ids.add(wall.owner_room_id)
        room_ids.update(wall.shared_with_room_ids or [])
        for room_id in room_ids:
            mapping.setdefault(wall.id, set()).add(room_id)
    return mapping


def _opening_counts_by_room(cbm: CanonicalBuildingModel) -> Dict[str, Dict[str, int]]:
    wall_rooms = _wall_to_room_ids(cbm)
    counts: Dict[str, Dict[str, int]] = {}
    for opening in cbm.openings:
        kind = opening.opening_type
        if kind not in {"door", "window", "ventilator"}:
            continue
        for room_id in wall_rooms.get(opening.wall_id, set()):
            room_counts = counts.setdefault(room_id, {"door": 0, "window": 0, "ventilator": 0})
            room_counts[kind] += 1
    return counts


class BylawsEngine:
    @staticmethod
    def packs() -> List[Dict[str, Any]]:
        return [
            {
                "id": jurisdiction_id,
                "jurisdiction_status": "SUPPORTED",
                "rule_set_version": JURISDICTIONS[jurisdiction_id].rule_set_version,
                "source_reference": JURISDICTIONS[jurisdiction_id].source_reference,
                "source_type": JURISDICTIONS[jurisdiction_id].source_type,
                "effective_date": JURISDICTIONS[jurisdiction_id].effective_date or "NOT VERIFIED",
                "provenance": JURISDICTIONS[jurisdiction_id].provenance,
                **values,
            }
            for jurisdiction_id, values in PACKS.items()
        ]

    @staticmethod
    def jurisdictions() -> List[Dict[str, Any]]:
        return [jurisdiction.model_dump() for jurisdiction in JURISDICTIONS.values()]

    @staticmethod
    def evaluate(plan: FloorPlan, pack_id: Optional[str] = None) -> BylawsReport:
        requested_id = pack_id or DEFAULT_JURISDICTION_ID
        values = legacy_pack_values(requested_id)
        if values is None:
            return BylawsReport(
                pack_id=requested_id,
                pack_name="Unsupported jurisdiction",
                passed=False,
                checks=[],
                notes=[
                    f"No configured rules exist for jurisdiction '{requested_id}'. Compliance cannot be evaluated.",
                    M8_DISCLAIMER,
                ],
            )

        checks: List[BylawsCheck] = []
        width = plan.plot.width
        length = plan.plot.length
        covered = sum(
            room.width * room.length
            for room in plan.rooms
            if getattr(room, "type", "") not in GROUND_EXCLUDED_TYPES | {"parking"}
        )
        coverage = (covered / max(1.0, width * length)) * 100
        min_x = min((room.x for room in plan.rooms), default=0.0)
        min_y = min((room.y for room in plan.rooms), default=0.0)
        max_x = max(((room.x + room.width) for room in plan.rooms), default=0.0)
        max_y = max(((room.y + room.length) for room in plan.rooms), default=0.0)
        front = min_y
        rear = max(0.0, length - max_y)
        left = min_x
        right = max(0.0, width - max_x)

        checks.append(BylawsCheck(id="coverage", title="Ground coverage", status="pass" if coverage <= values["coverage"] + 0.1 else "fail", detail=f"Coverage {coverage:.1f}% (limit ~{values['coverage']}%).", required=f"<= {values['coverage']}%", actual=f"{coverage:.1f}%"))
        checks.append(BylawsCheck(id="front", title="Front setback (concept)", status="pass" if front >= values["front"] - 0.1 else "warn", detail=f"Observed front clearance {front:.1f} ft.", required=f">= {values['front']} ft", actual=f"{front:.1f} ft"))
        checks.append(BylawsCheck(id="rear", title="Rear setback (concept)", status="pass" if rear >= values["rear"] - 0.1 else "warn", detail=f"Observed rear clearance {rear:.1f} ft.", required=f">= {values['rear']} ft", actual=f"{rear:.1f} ft"))
        checks.append(BylawsCheck(id="left", title="Left setback (concept)", status="pass" if left >= values["side"] - 0.1 else "warn", detail=f"Observed left clearance {left:.1f} ft.", required=f">= {values['side']} ft", actual=f"{left:.1f} ft"))
        checks.append(BylawsCheck(id="right", title="Right setback (concept)", status="pass" if right >= values["side"] - 0.1 else "warn", detail=f"Observed right clearance {right:.1f} ft.", required=f">= {values['side']} ft", actual=f"{right:.1f} ft"))

        if values.get("parking"):
            has_parking = any(
                getattr(room, "type", "") in {"garage", "parking"}
                or "parking" in (room.name or "").lower()
                or "garage" in (room.name or "").lower()
                for room in plan.rooms
            )
            checks.append(BylawsCheck(id="parking", title="Parking provision (concept)", status="pass" if has_parking else "warn", detail="Parking/garage found." if has_parking else "No explicit parking/garage detected; verify requirement.", required="As per authority/plot category", actual="Present" if has_parking else "Not detected"))

        passed = all(check.status == "pass" for check in checks)
        return BylawsReport(
            pack_id=requested_id,
            pack_name=values["name"],
            passed=passed,
            checks=checks,
            notes=[values["notes"], M8_DISCLAIMER],
        )

    @staticmethod
    def _result(
        rule: BylawRule,
        status: str,
        actual: str,
        required: str,
        explanation: str,
        actual_value: Any = None,
        required_value: Any = None,
        source_entity_ids: Optional[List[str]] = None,
    ) -> ComplianceResult:
        return ComplianceResult(
            rule_id=rule.rule_id,
            jurisdiction_id=rule.jurisdiction_id,
            category=rule.category,
            title=rule.title,
            status=status,
            actual=actual,
            actual_value=actual_value,
            required=required,
            required_value=required_value,
            explanation=explanation,
            source_reference=rule.source_reference,
            source_type=rule.source_type,
            document_identifier=rule.document_identifier,
            source_url=rule.source_url,
            effective_date=rule.effective_date or "NOT VERIFIED",
            provenance=rule.provenance,
            rule_version=rule.version,
            input_source="canonical_cbm",
            source_entity_ids=source_entity_ids or [],
        )

    @staticmethod
    def _not_evaluated(rule: BylawRule, explanation: str) -> ComplianceResult:
        return BylawsEngine._result(
            rule,
            "NOT_EVALUATED",
            "NOT PROVIDED",
            rule.requirement,
            f"{explanation} No PASS or FAIL outcome is claimed.",
            required_value=rule.value,
        )

    @staticmethod
    def _rule_map(jurisdiction_id: str) -> Dict[str, BylawRule]:
        jurisdiction = get_jurisdiction(jurisdiction_id)
        return {rule.rule_id: rule for rule in (jurisdiction.rules if jurisdiction else [])}

    @staticmethod
    def _overall_status(results: List[ComplianceResult]) -> str:
        verified = [result for result in results if result.provenance == "verified_source_backed"]
        unevaluated = [result for result in results if result.status == "NOT_EVALUATED"]
        if not verified or unevaluated:
            return "NOT_DETERMINED"
        if any(result.status == "FAIL" for result in verified):
            return "NON_COMPLIANT"
        if any(result.status == "WARNING" for result in verified):
            return "WARNING"
        return "COMPLIANT"

    @staticmethod
    def evaluate_cbm(cbm: CanonicalBuildingModel, pack_id: Optional[str] = None) -> Dict[str, Any]:
        requested_id = pack_id or DEFAULT_JURISDICTION_ID
        jurisdiction = get_jurisdiction(requested_id)
        if jurisdiction is None:
            return ComplianceReport(
                project_id=cbm.project_id,
                pack_id=requested_id,
                pack_name="Unsupported jurisdiction",
                jurisdiction_id=requested_id,
                requested_jurisdiction_id=requested_id,
                jurisdiction_name=f"Unsupported jurisdiction: {requested_id}",
                jurisdiction_status="UNSUPPORTED",
                rule_set_version="NOT_AVAILABLE",
                overall_status="NOT_EVALUATED",
                compliance_determinable=False,
                verified_source_backed=False,
                checks=[],
                missing_rules=list(CANONICAL_RULE_IDS),
                notes=[
                    f"No configured rules exist for jurisdiction '{requested_id}'. Compliance cannot be evaluated.",
                    "No rules from another city, province, or country were applied.",
                    M8_DISCLAIMER,
                ],
                disclaimer=M8_DISCLAIMER,
            ).model_dump()

        rules = BylawsEngine._rule_map(requested_id)
        results: List[ComplianceResult] = []

        def apply(rule_key: str, builder) -> None:
            rule = rules.get(RULE_IDS[rule_key])
            if rule is None:
                results.append(BylawsEngine._not_evaluated(
                    BylawRule(
                        rule_id=f"M8-MISSING-{rule_key.upper()}",
                        jurisdiction_id=requested_id,
                        category=rule_key,
                        title=f"Missing {rule_key} rule",
                        requirement="Rule unavailable",
                        source_reference=jurisdiction.source_reference,
                        source_type=jurisdiction.source_type,
                        effective_date=jurisdiction.effective_date,
                        version=jurisdiction.rule_set_version,
                        provenance=jurisdiction.provenance,
                    )
                    , "No configured rule exists for this check."
                ))
                return
            results.append(builder(rule))

        plot_width = float(cbm.site.plot_width)
        plot_length = float(cbm.site.plot_length)
        plot_area = max(1.0, plot_width * plot_length)
        extents = _room_extents(cbm)
        ground_level_id = cbm.levels[0].level_id if cbm.levels else None
        ground_rooms = [room for room in cbm.rooms if ground_level_id is not None and room.level_id == ground_level_id]
        far_rooms = [room for room in cbm.rooms if room.room_type not in FAR_EXCLUDED_TYPES]

        def coverage_result(rule: BylawRule) -> ComplianceResult:
            if not ground_rooms:
                return BylawsEngine._not_evaluated(rule, "No ground-level rooms are available in the CBM.")
            covered = sum(room.area_sqft for room in ground_rooms if room.room_type not in GROUND_EXCLUDED_TYPES)
            value = round((covered / plot_area) * 100, 1)
            limit = float(rule.value["maximum_percent"])
            status = _status_for_limit(value, limit, 0.1)
            return BylawsEngine._result(
                rule,
                status,
                f"{value}%",
                rule.requirement,
                f"Ground-level room polygon area is {value}% of the canonical plot area ({plot_area:.2f} sq ft).",
                value,
                limit,
                [room.id for room in ground_rooms],
            )

        def far_result(rule: BylawRule) -> ComplianceResult:
            if not far_rooms:
                return BylawsEngine._not_evaluated(rule, "No countable room area is available in the CBM.")
            value = round(sum(room.area_sqft for room in far_rooms) / plot_area, 2)
            limit = float(rule.value["maximum_ratio"])
            status = _status_for_limit(value, limit, 0.05)
            return BylawsEngine._result(
                rule,
                status,
                str(value),
                rule.requirement,
                f"Countable CBM room area divided by canonical plot area is {value}.",
                value,
                limit,
                [room.id for room in far_rooms],
            )

        def setback_result(key: str, axis_value: float):
            def builder(rule: BylawRule) -> ComplianceResult:
                if extents is None:
                    return BylawsEngine._not_evaluated(rule, "No room polygon geometry is available in the CBM.")
                minimum = float(rule.value["minimum_ft"])
                status = _status_for_minimum(axis_value, minimum, 0.1)
                return BylawsEngine._result(
                    rule,
                    status,
                    f"{axis_value} ft",
                    rule.requirement,
                    f"Measured from canonical CBM room polygon extents across {len(cbm.rooms)} room(s).",
                    axis_value,
                    minimum,
                    [room.id for room in cbm.rooms],
                )
            return builder

        def height_result(rule: BylawRule) -> ComplianceResult:
            if not cbm.levels:
                return BylawsEngine._not_evaluated(rule, "No canonical building levels are available in the CBM.")
            tops = [level.elevation + (level.floor_to_floor_height or level.height) for level in cbm.levels]
            value = round(max(tops), 2)
            limit = float(rule.value["maximum_ft"])
            status = _status_for_limit(value, limit, 0.1)
            return BylawsEngine._result(
                rule,
                status,
                f"{value} ft",
                rule.requirement,
                "Measured from canonical level elevation plus level height/floor-to-floor height.",
                value,
                limit,
                [level.level_id for level in cbm.levels],
            )

        def storeys_result(rule: BylawRule) -> ComplianceResult:
            if not cbm.levels:
                return BylawsEngine._not_evaluated(rule, "No canonical building levels are available in the CBM.")
            value = len(cbm.levels)
            limit = int(rule.value["maximum_storeys"])
            status = _status_for_limit(value, limit, 0)
            return BylawsEngine._result(
                rule,
                status,
                f"{value} storeys",
                rule.requirement,
                "Counted canonical building levels in the CBM.",
                value,
                limit,
                [level.level_id for level in cbm.levels],
            )

        def parking_result(rule: BylawRule) -> ComplianceResult:
            required = bool(rule.value["required"])
            has_parking = any(
                room.room_type in {"parking", "garage"}
                or "parking" in (room.name or "").lower()
                or "garage" in (room.name or "").lower()
                for room in cbm.rooms
            )
            if not required:
                return BylawsEngine._result(
                    rule,
                    "PASS",
                    "Not required",
                    rule.requirement,
                    "Provisional baseline does not require an explicit parking area for this jurisdiction.",
                    has_parking,
                    False,
                )
            status = "PASS" if has_parking else "FAIL"
            return BylawsEngine._result(
                rule,
                status,
                "Present" if has_parking else "Not provided",
                rule.requirement,
                "Searched canonical room types and names for an explicit parking/garage area.",
                has_parking,
                True,
                [room.id for room in cbm.rooms if room.room_type in {"parking", "garage"}],
            )

        counts = _opening_counts_by_room(cbm)
        habitable_rooms: List[RoomPolygon] = [
            room for room in cbm.rooms if room.room_type not in HABITABLE_EXCLUDED_TYPES
        ]

        def ventilation_result(rule: BylawRule) -> ComplianceResult:
            if not habitable_rooms:
                return BylawsEngine._not_evaluated(rule, "No countable habitable rooms are available in the CBM.")
            missing = [
                room.id for room in habitable_rooms
                if counts.get(room.id, {}).get("window", 0) + counts.get(room.id, {}).get("ventilator", 0) < 1
            ]
            status = "PASS" if not missing else "FAIL"
            actual = f"{len(habitable_rooms) - len(missing)}/{len(habitable_rooms)} habitable rooms served"
            return BylawsEngine._result(
                rule,
                status,
                actual,
                rule.requirement,
                "Checked canonical openings attached to host walls of each countable habitable room."
                + (f" Unserved rooms: {', '.join(missing)}." if missing else ""),
                len(habitable_rooms) - len(missing),
                1,
                [room.id for room in habitable_rooms],
            )

        def room_door_result(rule: BylawRule) -> ComplianceResult:
            if not habitable_rooms:
                return BylawsEngine._not_evaluated(rule, "No countable habitable rooms are available in the CBM.")
            missing = [
                room.id for room in habitable_rooms
                if counts.get(room.id, {}).get("door", 0) < 1
            ]
            status = "PASS" if not missing else "FAIL"
            actual = f"{len(habitable_rooms) - len(missing)}/{len(habitable_rooms)} habitable rooms served"
            return BylawsEngine._result(
                rule,
                status,
                actual,
                rule.requirement,
                "Checked canonical door openings attached to host walls of each countable habitable room."
                + (f" Unserved rooms: {', '.join(missing)}." if missing else ""),
                len(habitable_rooms) - len(missing),
                1,
                [room.id for room in habitable_rooms],
            )

        def stair_result(rule: BylawRule) -> ComplianceResult:
            if not cbm.levels:
                return BylawsEngine._not_evaluated(rule, "No canonical building levels are available in the CBM.")
            if len(cbm.levels) <= 1:
                return BylawsEngine._result(
                    rule,
                    "PASS",
                    "Not applicable to single-storey CBM",
                    rule.requirement,
                    "Provisional rule applies only when more than one canonical level is present.",
                    len(cbm.stairs),
                    1,
                )
            status = "PASS" if cbm.stairs else "FAIL"
            return BylawsEngine._result(
                rule,
                status,
                f"{len(cbm.stairs)} stair flight(s)",
                rule.requirement,
                "Counted canonical stair flights in the CBM.",
                len(cbm.stairs),
                1,
                [stair.id for stair in cbm.stairs],
            )

        apply("coverage", coverage_result)
        apply("far", far_result)
        if extents is None:
            min_x = min_y = max_x = max_y = 0.0
        else:
            min_x, min_y, max_x, max_y = extents
        apply("front_setback", setback_result("front_setback", round(min_y, 1)))
        apply("rear_setback", setback_result("rear_setback", round(max(0.0, plot_length - max_y), 1)))
        apply("left_setback", setback_result("left_setback", round(min_x, 1)))
        apply("right_setback", setback_result("right_setback", round(max(0.0, plot_width - max_x), 1)))
        apply("height", height_result)
        apply("storeys", storeys_result)
        apply("parking", parking_result)
        apply("ventilation", ventilation_result)
        apply("stair_safety", stair_result)
        apply("room_door_safety", room_door_result)

        overall_status = BylawsEngine._overall_status(results)
        verified_source_backed = bool(results) and all(
            result.provenance == "verified_source_backed" for result in results
        )
        compliance_determinable = verified_source_backed and overall_status in {
            "COMPLIANT",
            "NON_COMPLIANT",
            "WARNING",
        }
        return ComplianceReport(
            project_id=cbm.project_id,
            pack_id=requested_id,
            pack_name=jurisdiction.display_name,
            jurisdiction_id=requested_id,
            requested_jurisdiction_id=requested_id,
            jurisdiction_name=jurisdiction.display_name,
            jurisdiction_status="SUPPORTED",
            rule_set_version=jurisdiction.rule_set_version,
            overall_status=overall_status,
            compliance_determinable=compliance_determinable,
            verified_source_backed=verified_source_backed,
            checks=results,
            missing_rules=[result.rule_id for result in results if result.status == "NOT_EVALUATED"],
            notes=[
                jurisdiction.notes,
                "All active M8 rule values are user-configured provisional baseline values, not verified regulations.",
                "No authoritative source URL or effective date was inspected; effective dates are reported as NOT VERIFIED.",
                "Geometry validation remains separate from legal/bylaw compliance.",
                M8_DISCLAIMER,
            ],
            disclaimer=M8_DISCLAIMER,
        ).model_dump()
