import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.bylaws_config import DEFAULT_SETBACKS, JURISDICTIONS, RULE_IDS
from app.models.cbm_schemas import (
    BuildingLevel,
    CanonicalBuildingModel,
    Opening,
    RoomPolygon,
    SiteGeometry,
    WallSegment,
)
from app.services.bylaws_engine import BylawsEngine
from app.services.constraint_engine import SETBACKS

OUT = Path(__file__).resolve().parent


def compliant_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_evidence_compliant",
        title="M8 evidence compliant benchmark",
        site=SiteGeometry(site_id="site_m8_evidence", plot_width=30.0, plot_length=45.0, total_area_sqft=1350.0, setbacks=dict(DEFAULT_SETBACKS)),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=11.0)],
        walls=[
            WallSegment(id="wall_south", level_id="lvl_0", start=(10.0, 10.0), end=(25.0, 10.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_west", level_id="lvl_0", start=(10.0, 10.0), end=(10.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_north", level_id="lvl_0", start=(10.0, 30.0), end=(25.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_east", level_id="lvl_0", start=(25.0, 10.0), end=(25.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
        ],
        rooms=[
            RoomPolygon(id="room_living", level_id="lvl_0", name="Living Room", room_type="living_room", polygon=[(10.0, 10.0), (25.0, 10.0), (25.0, 30.0), (10.0, 30.0)], area_sqft=300.0)
        ],
        openings=[
            Opening(id="door_main", wall_id="wall_south", level_id="lvl_0", opening_type="door", offset_from_start=2.0, width=3.5, height=7.0),
            Opening(id="window_main", wall_id="wall_west", level_id="lvl_0", opening_type="window", offset_from_start=4.0, width=4.0, height=4.0, sill_height=3.0),
        ],
    )


def violation_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_evidence_violation",
        title="M8 evidence known-violation benchmark",
        site=SiteGeometry(site_id="site_violation", plot_width=20.0, plot_length=30.0, total_area_sqft=600.0),
        levels=[
            BuildingLevel(level_id="lvl_0", index=0, name="Ground", elevation=0.0, height=15.0),
            BuildingLevel(level_id="lvl_1", index=1, name="First", elevation=15.0, height=15.0),
            BuildingLevel(level_id="lvl_2", index=2, name="Second", elevation=30.0, height=15.0),
        ],
        rooms=[
            RoomPolygon(id="room_overbuild", level_id="lvl_0", name="Overbuild", room_type="living_room", polygon=[(0.0, 0.0), (20.0, 0.0), (20.0, 30.0), (0.0, 30.0)], area_sqft=600.0)
        ],
    )


def missing_input_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_evidence_missing_input",
        title="M8 evidence missing-input benchmark",
        site=SiteGeometry(site_id="site_missing", plot_width=30.0, plot_length=45.0, total_area_sqft=1350.0),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground", elevation=0.0, height=11.0)],
    )


def write_json(name, data):
    path = OUT / name
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    return path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cbm = compliant_cbm()
    supported = BylawsEngine.evaluate_cbm(cbm, "pakistan_generic")
    violation = BylawsEngine.evaluate_cbm(violation_cbm(), "pakistan_generic")
    unsupported = BylawsEngine.evaluate_cbm(cbm, "unknown_authority")
    missing = BylawsEngine.evaluate_cbm(missing_input_cbm(), "pakistan_generic")

    supported_path = write_json("m8_supported_report.json", supported)
    violation_path = write_json("m8_known_violation_report.json", violation)
    unsupported_path = write_json("m8_unsupported_report.json", unsupported)
    missing_path = write_json("m8_missing_input_report.json", missing)

    setback_source = {
        "authoritative_source": "backend/app/bylaws_config.py::DEFAULT_SETBACKS",
        "values": DEFAULT_SETBACKS,
        "consumers": [
            "backend/app/models/cbm_schemas.py::SiteGeometry.setbacks",
            "backend/app/services/constraint_engine.py::SETBACKS",
            "backend/app/services/constraint_engine.py::build_site_constraints",
            "backend/app/services/geometry_validation.py::ArchitecturalGeometryValidator.buildable_bounds",
            "backend/app/bylaws_config.py::JURISDICTIONS",
        ],
        "runtime_constraint_engine_values": SETBACKS,
        "single_source_values_match": SETBACKS == DEFAULT_SETBACKS,
    }
    setback_path = write_json("m8_setback_consolidation.json", setback_source)

    trace_rows = []
    for jurisdiction_id, jurisdiction in JURISDICTIONS.items():
        for rule in jurisdiction.rules:
            trace_rows.append(
                {
                    "rule_id": rule.rule_id,
                    "jurisdiction": jurisdiction_id,
                    "requirement": rule.requirement,
                    "source_reference": rule.source_reference,
                    "document_identifier": rule.document_identifier,
                    "effective_date": rule.effective_date or "NOT VERIFIED",
                    "provenance": rule.provenance,
                    "implementation_location": "backend/app/services/bylaws_engine.py::evaluate_cbm",
                    "test_evidence": "backend/tests/test_m8_bylaws.py",
                }
            )
    trace_path = write_json("m8_rule_traceability.json", trace_rows)

    table = ["| Rule ID | Jurisdiction | Requirement | Source/reference | Effective date | Implementation | Test evidence |"]
    table.append("|---|---|---|---|---|---|---|")
    for row in trace_rows:
        table.append(
            "| {rule_id} | {jurisdiction} | {requirement} | {source} ({document}) | {effective_date} | {implementation} | {test_evidence} |".format(
                rule_id=row["rule_id"],
                jurisdiction=row["jurisdiction"],
                requirement=row["requirement"],
                source=row["source_reference"],
                document=row["document_identifier"],
                effective_date=row["effective_date"],
                implementation=row["implementation_location"],
                test_evidence=row["test_evidence"],
            )
        )
    table_path = OUT / "m8_rule_traceability_table.md"
    table_path.write_text("\n".join(table) + "\n", encoding="utf-8")

    summary = {
        "supported_overall_status": supported["overall_status"],
        "supported_check_count": len(supported["checks"]),
        "violation_overall_status": violation["overall_status"],
        "violation_statuses": {check["rule_id"]: check["status"] for check in violation["checks"]},
        "unsupported_overall_status": unsupported["overall_status"],
        "unsupported_missing_rule_count": len(unsupported["missing_rules"]),
        "missing_input_not_evaluated_count": sum(1 for check in missing["checks"] if check["status"] == "NOT_EVALUATED"),
        "rule_trace_rows": len(trace_rows),
        "rule_ids": list(RULE_IDS.values()),
        "files": {
            path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (
                supported_path,
                violation_path,
                unsupported_path,
                missing_path,
                setback_path,
                trace_path,
                table_path,
            )
        },
    }
    summary_path = write_json("m8_evidence_summary.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"summary_file={summary_path}")


if __name__ == "__main__":
    main()
