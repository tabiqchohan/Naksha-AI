import json
import time
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.project_models import Project
from app.services.project_revision_service import (
    current_revision,
    prepare_saved_payload,
    validate_payload_cbm,
    websocket_user,
)
from app.services import operational_monitoring as ops

router = APIRouter(prefix="/ws", tags=["collaboration"])

MAX_MESSAGE_BYTES = 100000
MAX_MESSAGES_PER_MINUTE = 60


@dataclass
class CollaborationConnection:
    websocket: WebSocket
    user_id: int
    username: str
    msg_window_start: float = field(default_factory=time.time)
    msg_count: int = 0


def _extract_token(websocket: WebSocket) -> Optional[str]:
    authorization = websocket.headers.get("authorization")
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(None, 1)[1].strip()
    protocol = websocket.headers.get("sec-websocket-protocol")
    if protocol:
        for entry in protocol.split(","):
            parts = entry.strip().split()
            if len(parts) == 2 and parts[0].lower() in {"bearer", "access_token"}:
                return parts[1].strip()
    return websocket.query_params.get("token")


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[CollaborationConnection]] = {}

    async def connect(self, project_id: str, connection: CollaborationConnection):
        await connection.websocket.accept()
        self.active_connections.setdefault(project_id, []).append(connection)

    def disconnect(self, project_id: str, connection: CollaborationConnection):
        connections = self.active_connections.get(project_id, [])
        if connection in connections:
            connections.remove(connection)
        if not connections:
            self.active_connections.pop(project_id, None)

    async def send(self, connection: CollaborationConnection, message: dict):
        try:
            await connection.websocket.send_json(message)
        except Exception:
            pass

    async def broadcast(self, project_id: str, message: dict, sender: CollaborationConnection):
        stale = []
        for connection in list(self.active_connections.get(project_id, [])):
            if connection is sender:
                continue
            try:
                await connection.websocket.send_json(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(project_id, connection)


manager = ConnectionManager()


def _message_error(code: str, message: str, **extra):
    return {"type": "error", "code": code, "message": message, **extra}


def _parse_message(raw: str):
    if len(raw.encode("utf-8")) > MAX_MESSAGE_BYTES:
        return None, _message_error("MESSAGE_TOO_LARGE", "Collaboration message exceeds size limit")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None, _message_error("INVALID_JSON", "Collaboration message must be valid JSON")
    if not isinstance(payload, dict):
        return None, _message_error("INVALID_MESSAGE", "Collaboration message must be an object")
    message_type = payload.get("type")
    if message_type not in {"cbm_update", "presence", "ping"}:
        return None, _message_error("UNSUPPORTED_MESSAGE_TYPE", "Unsupported collaboration message type")
    return payload, None


async def _handle_cbm_update(
    project_id: str,
    connection: CollaborationConnection,
    payload: dict,
    db: Session,
    user,
):
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project or project.user_id != connection.user_id:
        await manager.send(connection, _message_error("FORBIDDEN", "Project access is forbidden"))
        return

    expected_revision = payload.get("expected_revision")
    if expected_revision is None:
        await manager.send(
            connection,
            _message_error(
                "REVISION_REQUIRED",
                "An expected_revision is required for collaboration updates",
                current_revision=current_revision(project),
            ),
        )
        return

    cbm_data = payload.get("cbm")
    if not isinstance(cbm_data, dict):
        await manager.send(connection, _message_error("INVALID_CBM", "A canonical building model object is required"))
        return

    source_data = deepcopy(project.floor_plan_data or {})
    source_data["cbm"] = cbm_data
    try:
        validate_payload_cbm(source_data)
        stored_data, revision, _ = prepare_saved_payload(
            project,
            source_data,
            user,
            change_metadata={
                "action": "collaboration_cbm_update",
                "request_id": payload.get("request_id"),
            },
            expected_revision=expected_revision,
        )
        project.floor_plan_data = stored_data
        db.commit()
    except Exception as exc:
        db.rollback()
        status = getattr(exc, "status_code", None)
        if status == 409:
            detail = getattr(exc, "detail", {})
            actual = detail.get("current_revision") if isinstance(detail, dict) else current_revision(project)
            await manager.send(
                connection,
                _message_error(
                    "REVISION_CONFLICT",
                    "Project revision conflict",
                    current_revision=actual,
                    expected_revision=expected_revision,
                ),
            )
            return
        await manager.send(connection, _message_error("UPDATE_REJECTED", "Collaboration update was rejected"))
        return

    broadcast = {
        "type": "cbm_update",
        "project_id": project_id,
        "revision": revision,
        "cbm": cbm_data,
        "actor": {"id": connection.user_id, "username": connection.username},
        "request_id": payload.get("request_id"),
    }
    await manager.send(connection, broadcast)
    await manager.broadcast(project_id, broadcast, connection)


@router.websocket("/projects/{project_id}")
async def project_websocket_endpoint(websocket: WebSocket, project_id: str):
    token = _extract_token(websocket)
    db: Session = SessionLocal()
    connection: Optional[CollaborationConnection] = None
    try:
        if not token:
            ops.record_websocket_auth_failure("missing_token")
            await websocket.close(code=4401)
            return
        try:
            user = websocket_user(token, db)
        except Exception:
            ops.record_websocket_auth_failure("invalid_token")
            await websocket.close(code=4401)
            return

        project = db.query(Project).filter(Project.project_id == project_id).first()
        if not project or project.user_id != user.id:
            ops.record_websocket_auth_failure("forbidden_project")
            await websocket.close(code=4403)
            return

        connection = CollaborationConnection(
            websocket=websocket,
            user_id=user.id,
            username=user.username,
        )
        await manager.connect(project_id, connection)
        ops.record_websocket_connection()

        while True:
            raw = await websocket.receive_text()
            now = time.time()
            if now - connection.msg_window_start >= 60:
                connection.msg_window_start = now
                connection.msg_count = 0
            connection.msg_count += 1
            if connection.msg_count > MAX_MESSAGES_PER_MINUTE:
                await manager.send(connection, _message_error("RATE_LIMITED", "Too many collaboration messages; please slow down."))
                continue
            payload, error = _parse_message(raw)
            if error:
                await manager.send(connection, error)
                continue
            message_type = payload["type"]
            if message_type == "ping":
                await manager.send(connection, {"type": "pong", "project_id": project_id})
                continue
            if message_type == "presence":
                await manager.broadcast(
                    project_id,
                    {
                        "type": "presence",
                        "project_id": project_id,
                        "actor": {"id": user.id, "username": user.username},
                        "revision": current_revision(project),
                    },
                    connection,
                )
                continue
            await _handle_cbm_update(project_id, connection, payload, db, user)
    except WebSocketDisconnect:
        pass
    except Exception:
        ops.record_websocket_error("unhandled")
    finally:
        if connection is not None:
            manager.disconnect(project_id, connection)
        db.close()
