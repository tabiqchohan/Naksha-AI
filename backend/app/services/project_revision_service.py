from copy import deepcopy
from datetime import datetime, timezone

from fastapi import HTTPException

from app.auth.auth_utils import verify_token
from app.models.cbm_schemas import CanonicalBuildingModel
from app.services.cbm_adapter import CBMAdapter

INITIAL_REVISION = 1


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_payload(payload):
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="floor_plan_data must be an object")
    return deepcopy(payload)


def validate_payload_cbm(payload):
    cbm_data = payload.get("cbm") if isinstance(payload, dict) else None
    if cbm_data is None:
        return None
    try:
        cbm = CanonicalBuildingModel.model_validate(cbm_data)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Malformed canonical building model: {str(exc)}") from exc
    errors = CBMAdapter.validate_cbm(cbm)
    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return cbm


def current_revision(project) -> int:
    payload = project.floor_plan_data if project and isinstance(project.floor_plan_data, dict) else {}
    try:
        value = int(payload.get("revision") or INITIAL_REVISION)
    except (TypeError, ValueError):
        return INITIAL_REVISION
    return max(INITIAL_REVISION, value)


def assert_expected_revision(project, expected_revision):
    if expected_revision is None:
        return current_revision(project)
    try:
        expected = int(expected_revision)
    except (TypeError, ValueError):
        raise HTTPException(status_code=409, detail="Invalid expected revision") from None
    actual = current_revision(project)
    if expected != actual:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Project revision conflict",
                "expected_revision": expected,
                "current_revision": actual,
            },
        )
    return actual


def prepare_saved_payload(project, payload, actor, change_metadata=None, expected_revision=None, is_new=False, project_id=None):
    data = normalize_payload(payload)
    data.pop("revisions", None)
    validate_payload_cbm(data)
    existing_revisions = []
    if project is not None and not is_new:
        assert_expected_revision(project, expected_revision)
        source = project.floor_plan_data if isinstance(project.floor_plan_data, dict) else {}
        existing_revisions = list(source.get("revisions") or [])
        next_revision = current_revision(project) + 1
    else:
        next_revision = INITIAL_REVISION

    timestamp = _utc_now()
    data["revision"] = next_revision
    data["last_saved_at"] = timestamp
    data["last_actor"] = {"id": actor.id, "username": actor.username}
    snapshot = deepcopy(data)
    record = {
        "revision": next_revision,
        "project_id": project.project_id if project is not None else (project_id or data.get("id")),
        "actor": {"id": actor.id, "username": actor.username},
        "timestamp": timestamp,
        "change_metadata": deepcopy(change_metadata or {}),
        "floor_plan_data": snapshot,
    }
    existing_revisions.append(record)
    data["revisions"] = existing_revisions
    return data, next_revision, record


def revision_history(project):
    payload = project.floor_plan_data if isinstance(project.floor_plan_data, dict) else {}
    revisions = list(payload.get("revisions") or [])
    revisions.sort(key=lambda item: item.get("revision", 0))
    return revisions


def revision_snapshot(project, revision):
    try:
        target = int(revision)
    except (TypeError, ValueError):
        raise HTTPException(status_code=404, detail="Revision not found") from None
    for record in revision_history(project):
        if record.get("revision") == target:
            return deepcopy(record.get("floor_plan_data") or {})
    if target == current_revision(project) and isinstance(project.floor_plan_data, dict):
        return deepcopy(project.floor_plan_data)
    raise HTTPException(status_code=404, detail="Revision not found")


def revision_metadata(revision_record):
    return {key: value for key, value in revision_record.items() if key != "floor_plan_data"}


def websocket_user(token, db):
    from app.models.user_models import User

    credentials_exception = HTTPException(status_code=401, detail="Could not validate credentials")
    username = verify_token(token, credentials_exception)
    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")
    return user
