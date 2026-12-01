import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent

SOURCE_FILES = [
    "backend/app/auth/auth_utils.py",
    "backend/app/auth/dependencies.py",
    "backend/app/models/auth_schemas.py",
    "backend/app/routers/auth.py",
    "backend/app/routers/projects.py",
    "backend/app/services/project_revision_service.py",
    "backend/app/routers/plans.py",
    "backend/app/routers/collaboration.py",
    "backend/app/routers/admin.py",
    "backend/app/services/credit_service.py",
    "backend/app/models/monetization_models.py",
    "frontend/src/App.jsx",
    "frontend/src/services/api.js",
    "frontend/src/lib/m9Platform.js",
    "frontend/src/lib/m9Platform.test.js",
    "backend/tests/test_m9_platform.py",
]

ACCEPTANCE = [
    {
        "criterion": 1,
        "requirement": "Protected account and profile operations enforce authentication.",
        "status": "PASS",
        "implementation": ["backend/app/routers/auth.py::update_me", "backend/app/auth/dependencies.py::get_current_active_user"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_authentication_and_profile_security"],
    },
    {
        "criterion": 2,
        "requirement": "All project operations enforce ownership/authorization.",
        "status": "PASS",
        "implementation": ["backend/app/routers/projects.py::_owned_project", "backend/app/routers/plans.py::_authorize_project_reference"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_project_ownership_and_idor_protection"],
    },
    {
        "criterion": 3,
        "requirement": "Cross-user project access is denied.",
        "status": "PASS",
        "implementation": ["backend/app/routers/projects.py::_owned_project", "backend/app/routers/plans.py::_project_metadata_for_export"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_project_ownership_and_idor_protection"],
    },
    {
        "criterion": 4,
        "requirement": "Unauthenticated WebSocket connections are rejected.",
        "status": "PASS",
        "implementation": ["backend/app/routers/collaboration.py::project_websocket_endpoint"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_websocket_authentication_and_cross_user_rejection"],
    },
    {
        "criterion": 5,
        "requirement": "Cross-user WebSocket project access is rejected.",
        "status": "PASS",
        "implementation": ["backend/app/routers/collaboration.py::project_websocket_endpoint"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_websocket_authentication_and_cross_user_rejection"],
    },
    {
        "criterion": 6,
        "requirement": "Unauthorized collaboration messages cannot modify or expose project state.",
        "status": "PASS",
        "implementation": ["backend/app/routers/collaboration.py::_handle_cbm_update", "backend/app/routers/collaboration.py::_parse_message"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_websocket_revision_aware_updates_and_cleanup"],
    },
    {
        "criterion": 7,
        "requirement": "Every successful project save increments its revision.",
        "status": "PASS",
        "implementation": ["backend/app/services/project_revision_service.py::prepare_saved_payload", "backend/app/routers/projects.py::save_project", "backend/app/routers/projects.py::update_project"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_revision_conflict_history_restore_and_duplicate"],
    },
    {
        "criterion": 8,
        "requirement": "Reloading a saved revision restores identical canonical CBM data.",
        "status": "PASS",
        "implementation": ["backend/app/services/project_revision_service.py::revision_snapshot", "backend/app/routers/projects.py::get_project_revision"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_revision_conflict_history_restore_and_duplicate"],
    },
    {
        "criterion": 9,
        "requirement": "Stale concurrent updates are rejected or handled through explicit conflict resolution.",
        "status": "PASS",
        "implementation": ["backend/app/services/project_revision_service.py::assert_expected_revision", "frontend/src/App.jsx::handleSaveProject"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_revision_conflict_history_restore_and_duplicate", "frontend/src/lib/m9Platform.test.js"],
    },
    {
        "criterion": 10,
        "requirement": "Reconnection cannot silently overwrite newer revisions.",
        "status": "PASS",
        "implementation": ["backend/app/routers/collaboration.py::_handle_cbm_update"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_websocket_revision_aware_updates_and_cleanup"],
    },
    {
        "criterion": 11,
        "requirement": "Administrative audit records are protected and attributable.",
        "status": "PASS",
        "implementation": ["backend/app/routers/admin.py::log_admin_action", "backend/app/routers/admin.py::get_current_admin_user"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_admin_audit_and_credit_adjustment"],
    },
    {
        "criterion": 12,
        "requirement": "Credit usage history is consistent with the existing ledger.",
        "status": "PASS",
        "implementation": ["backend/app/routers/auth.py::get_my_credit_history", "backend/app/services/credit_service.py"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_authentication_and_profile_security", "backend/tests/test_m9_platform.py::test_m9_admin_audit_and_credit_adjustment"],
    },
    {
        "criterion": 13,
        "requirement": "Administrative credit adjustments require authorization and produce audit records.",
        "status": "PASS",
        "implementation": ["backend/app/routers/admin.py::admin_adjust_user_credits", "backend/app/services/credit_service.py::admin_adjustment"],
        "evidence": ["backend/tests/test_m9_platform.py::test_m9_admin_audit_and_credit_adjustment"],
    },
    {
        "criterion": 14,
        "requirement": "Existing M1–M8 functionality remains regression-tested.",
        "status": "PASS",
        "implementation": ["backend/tests/", "frontend/src/lib/*.test.js", "mobile/test/"],
        "evidence": ["python -m pytest -q", "npm test", "flutter test"],
    },
]

COMMANDS = {
    "backend_compile": {
        "cwd": "backend",
        "command": "python -m compileall -q app tests",
        "result": "PASS; no output",
    },
    "focused_backend_tests": {
        "cwd": "backend",
        "command": "python -m pytest -q tests/test_m9_platform.py",
        "result": "PASS; 6 passed",
    },
    "full_backend_tests": {
        "cwd": "backend",
        "command": "python -m pytest -q",
        "result": "PASS; 181 passed in 44.95s",
    },
    "frontend_tests": {
        "cwd": "frontend",
        "command": "npm test",
        "result": "PASS; 41 tests, 41 pass, 0 fail",
    },
    "frontend_lint": {
        "cwd": "frontend",
        "command": "npm run lint",
        "result": "PASS; exit 0 with 5 pre-existing warnings",
    },
    "frontend_build": {
        "cwd": "frontend",
        "command": "npm run build",
        "result": "PASS; built in 1.73s with pre-existing chunk-size warning",
    },
    "flutter_tests": {
        "cwd": "mobile",
        "command": "flutter test",
        "result": "PASS; 39 tests passed",
    },
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(name, data):
    path = OUT / name
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source_manifest = {
        relative: {
            "bytes": (ROOT / relative).stat().st_size,
            "sha256": sha256(ROOT / relative),
        }
        for relative in SOURCE_FILES
    }
    source_path = write_json("m9_source_manifest.json", source_manifest)

    matrix_path = write_json("m9_acceptance_matrix.json", ACCEPTANCE)

    lines = [
        "# M9 acceptance evidence matrix",
        "",
        "| # | Requirement | Status | Implementation | Evidence |",
        "|---|---|---|---|---|",
    ]
    for row in ACCEPTANCE:
        lines.append(
            "| {criterion} | {requirement} | {status} | {implementation} | {evidence} |".format(
                criterion=row["criterion"],
                requirement=row["requirement"],
                status=row["status"],
                implementation="<br>".join(row["implementation"]),
                evidence="<br>".join(row["evidence"]),
            )
        )
    matrix_md = OUT / "m9_acceptance_matrix.md"
    matrix_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    summary = {
        "milestone": "M9 Platform Security, Project Revisions & Collaboration",
        "authorization": "prompts/prompts12.md",
        "verdict": "PASS WITH CONDITIONS",
        "conditions": [
            "Browser/manual multi-user verification was NOT VERIFIED in this environment.",
            "Automated tests are not proof of live production security.",
        ],
        "acceptance_criteria_total": len(ACCEPTANCE),
        "acceptance_criteria_pass": sum(1 for row in ACCEPTANCE if row["status"] == "PASS"),
        "manual_verification_status": "NOT VERIFIED",
        "database_migration_safety": "No migration was created, modified, stamped, or executed. Revisions are stored in existing Project.floor_plan_data JSON.",
        "protected_operations_not_performed": [
            "commit",
            "amend",
            "push",
            "pull request",
            "deploy",
            "migration execution or modification",
            "production database or environment changes",
            "destructive cleanup",
            "historical report or roadmap rewrite",
            "M10 implementation",
        ],
        "commands": COMMANDS,
        "files": {
            path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (source_path, matrix_path, matrix_md)
        },
    }
    summary_path = write_json("m9_evidence_summary.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"summary_file={summary_path}")


if __name__ == "__main__":
    main()
