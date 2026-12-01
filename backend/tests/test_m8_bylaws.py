import pytest

from app.bylaws_config import (
    CANONICAL_RULE_IDS,
    DEFAULT_SETBACKS,
    JURISDICTIONS,
    M8_DISCLAIMER,
    RULE_IDS,
    SOURCE_REFERENCE,
)
from app.models.cbm_schemas import (
    BuildingLevel,
    CanonicalBuildingModel,
    Opening,
    RoomPolygon,
    SiteGeometry,
    WallSegment,
)
from app.services.bylaws_engine import BylawsEngine
from app.services.constraint_engine import GeometryBrief, SETBACKS, build_site_constraints
from app.services.geometry_validation import ArchitecturalGeometryValidator


@pytest.fixture
def compliant_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_compliant",
        title="M8 compliant benchmark",
        site=SiteGeometry(
            site_id="site_m8",
            plot_width=30.0,
            plot_length=45.0,
            marla_size=6.0,
            total_area_sqft=1350.0,
            setbacks=dict(DEFAULT_SETBACKS),
        ),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=11.0)],
        walls=[
            WallSegment(id="wall_south", level_id="lvl_0", start=(10.0, 10.0), end=(25.0, 10.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_west", level_id="lvl_0", start=(10.0, 10.0), end=(10.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_north", level_id="lvl_0", start=(10.0, 30.0), end=(25.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
            WallSegment(id="wall_east", level_id="lvl_0", start=(25.0, 10.0), end=(25.0, 30.0), thickness=0.75, height=11.0, wall_type="exterior", owner_room_id="room_living"),
        ],
        rooms=[
            RoomPolygon(
                id="room_living",
                level_id="lvl_0",
                name="Living Room",
                room_type="living_room",
                polygon=[(10.0, 10.0), (25.0, 10.0), (25.0, 30.0), (10.0, 30.0)],
                area_sqft=300.0,
            )
        ],
        openings=[
            Opening(id="door_main", wall_id="wall_south", level_id="lvl_0", opening_type="door", offset_from_start=2.0, width=3.5, height=7.0),
            Opening(id="window_main", wall_id="wall_west", level_id="lvl_0", opening_type="window", offset_from_start=4.0, width=4.0, height=4.0, sill_height=3.0),
        ],
    )


@pytest.fixture
def violation_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_violation",
        title="M8 known-violation benchmark",
        site=SiteGeometry(site_id="site_violation", plot_width=20.0, plot_length=30.0, total_area_sqft=600.0),
        levels=[
            BuildingLevel(level_id="lvl_0", index=0, name="Ground", elevation=0.0, height=15.0),
            BuildingLevel(level_id="lvl_1", index=1, name="First", elevation=15.0, height=15.0),
            BuildingLevel(level_id="lvl_2", index=2, name="Second", elevation=30.0, height=15.0),
        ],
        rooms=[
            RoomPolygon(
                id="room_overbuild",
                level_id="lvl_0",
                name="Overbuild",
                room_type="living_room",
                polygon=[(0.0, 0.0), (20.0, 0.0), (20.0, 30.0), (0.0, 30.0)],
                area_sqft=600.0,
            )
        ],
    )


@pytest.fixture
def missing_input_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_missing_input",
        title="M8 missing-input benchmark",
        site=SiteGeometry(site_id="site_missing", plot_width=30.0, plot_length=45.0, total_area_sqft=1350.0),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground", elevation=0.0, height=11.0)],
    )


def test_single_authoritative_setback_source():
    assert SETBACKS == DEFAULT_SETBACKS
    assert SiteGeometry(plot_width=40.0, plot_length=60.0).setbacks == DEFAULT_SETBACKS
    constraints = build_site_constraints(GeometryBrief(plot_width=40.0, plot_length=60.0))
    assert constraints.setbacks == DEFAULT_SETBACKS

    cbm = CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m8_setback_source",
        title="M8 setback source benchmark",
        site=SiteGeometry(site_id="site_source", plot_width=40.0, plot_length=60.0, setbacks={}),
        levels=[BuildingLevel(level_id="lvl_0", index=0, name="Ground", elevation=0.0, height=11.0)],
    )
    assert ArchitecturalGeometryValidator.buildable_bounds(cbm) == (
        DEFAULT_SETBACKS["left"],
        DEFAULT_SETBACKS["front"],
        40.0 - DEFAULT_SETBACKS["right"],
        60.0 - DEFAULT_SETBACKS["rear"],
    )


def test_rule_database_distinguishes_provisional_rules():
    assert len(JURISDICTIONS) >= 5
    for jurisdiction in JURISDICTIONS.values():
        assert jurisdiction.supported is True
        assert jurisdiction.effective_date is None
        assert jurisdiction.provenance == "user_configured_provisional"
        assert jurisdiction.source_url is None if hasattr(jurisdiction, "source_url") else True
        assert {rule.rule_id for rule in jurisdiction.rules} == set(CANONICAL_RULE_IDS)
        for rule in jurisdiction.rules:
            assert rule.source_reference == SOURCE_REFERENCE
            assert rule.effective_date is None
            assert rule.provenance == "user_configured_provisional"
            assert rule.source_url is None
            assert rule.applies_when


def test_known_violation_fixture_detects_expected_violations(violation_cbm):
    report = BylawsEngine.evaluate_cbm(violation_cbm, "pakistan_generic")
    statuses = {check["rule_id"]: check["status"] for check in report["checks"]}
    assert statuses[RULE_IDS["coverage"]] == "FAIL"
    assert statuses[RULE_IDS["front_setback"]] == "WARNING"
    assert statuses[RULE_IDS["height"]] == "FAIL"
    assert statuses[RULE_IDS["storeys"]] == "FAIL"
    assert statuses[RULE_IDS["ventilation"]] == "FAIL"
    assert statuses[RULE_IDS["room_door_safety"]] == "FAIL"
    assert statuses[RULE_IDS["stair_safety"]] == "FAIL"
    assert report["overall_status"] == "NOT_DETERMINED"
    assert report["compliance_determinable"] is False
    assert report["verified_source_backed"] is False
    assert report["legal_approval_claimed"] is False


def test_supported_report_provenance_and_effective_date(compliant_cbm):
    report = BylawsEngine.evaluate_cbm(compliant_cbm, "pakistan_generic")
    assert report["jurisdiction_status"] == "SUPPORTED"
    assert report["overall_status"] != "COMPLIANT"
    assert report["compliance_determinable"] is False
    assert report["verified_source_backed"] is False
    assert M8_DISCLAIMER in report["notes"]
    for check in report["checks"]:
        assert check["jurisdiction_id"] == "pakistan_generic"
        assert check["source_reference"] == SOURCE_REFERENCE
        assert check["effective_date"] == "NOT VERIFIED"
        assert check["provenance"] == "user_configured_provisional"
        assert check["input_source"] == "canonical_cbm"
        assert check["rule_version"]


def test_unsupported_jurisdiction_never_claims_compliance(compliant_cbm):
    report = BylawsEngine.evaluate_cbm(compliant_cbm, "unknown_authority")
    assert report["jurisdiction_status"] == "UNSUPPORTED"
    assert report["overall_status"] == "NOT_EVALUATED"
    assert report["compliance_determinable"] is False
    assert report["verified_source_backed"] is False
    assert report["checks"] == []
    assert set(report["missing_rules"]) == set(CANONICAL_RULE_IDS)
    assert any("another" in note for note in report["notes"])


def test_missing_inputs_are_not_evaluated(missing_input_cbm):
    report = BylawsEngine.evaluate_cbm(missing_input_cbm, "pakistan_generic")
    statuses = {check["rule_id"]: check["status"] for check in report["checks"]}
    assert statuses[RULE_IDS["coverage"]] == "NOT_EVALUATED"
    assert statuses[RULE_IDS["far"]] == "NOT_EVALUATED"
    assert statuses[RULE_IDS["front_setback"]] == "NOT_EVALUATED"
    assert statuses[RULE_IDS["ventilation"]] == "NOT_EVALUATED"
    assert statuses[RULE_IDS["room_door_safety"]] == "NOT_EVALUATED"
    assert set(report["missing_rules"]) >= {
        RULE_IDS["coverage"],
        RULE_IDS["far"],
        RULE_IDS["front_setback"],
        RULE_IDS["ventilation"],
        RULE_IDS["room_door_safety"],
    }


def test_supported_compliance_api_contract(client, user, compliant_cbm):
    response = client.post(
        "/api/v1/plans/cbm-compliance",
        json={"cbm": compliant_cbm.model_dump(mode="json"), "pack_id": "dha_lahore"},
        headers=user["headers"],
    )
    assert response.status_code == 200, response.text
    report = response.json()["compliance_report"]
    assert report["pack_id"] == "dha_lahore"
    assert report["jurisdiction_status"] == "SUPPORTED"
    assert report["legal_approval_claimed"] is False
    for check in report["checks"]:
        assert check["jurisdiction_id"] == "dha_lahore"
        assert check["source_reference"] == SOURCE_REFERENCE
        assert check["effective_date"] == "NOT VERIFIED"


def test_unsupported_compliance_api_contract(client, user, compliant_cbm):
    response = client.post(
        "/api/v1/plans/cbm-compliance",
        json={"cbm": compliant_cbm.model_dump(mode="json"), "pack_id": "unknown_authority"},
        headers=user["headers"],
    )
    assert response.status_code == 200, response.text
    report = response.json()["compliance_report"]
    assert report["jurisdiction_status"] == "UNSUPPORTED"
    assert report["overall_status"] == "NOT_EVALUATED"
    assert report["checks"] == []


def test_jurisdictions_api_contains_provenance(client):
    response = client.get("/api/v1/plans/bylaws/jurisdictions")
    assert response.status_code == 200, response.text
    jurisdictions = response.json()["jurisdictions"]
    assert len(jurisdictions) >= 5
    for jurisdiction in jurisdictions:
        assert jurisdiction["supported"] is True
        assert jurisdiction["effective_date"] is None
        assert jurisdiction["provenance"] == "user_configured_provisional"
        assert len(jurisdiction["rules"]) == len(CANONICAL_RULE_IDS)
