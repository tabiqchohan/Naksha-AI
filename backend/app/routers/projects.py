from copy import deepcopy
from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_active_user
from app.database import get_db
from app.models.project_models import Project
from app.models.user_models import User
from app.services.project_revision_service import (
    assert_expected_revision,
    current_revision,
    prepare_saved_payload,
    revision_history,
    revision_metadata,
    revision_snapshot,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


class ProjectCreate(BaseModel):
    title: str
    building_type: str = "house"
    floors: int = 1
    plot_width: float
    plot_length: float
    prompt: Optional[str] = ""
    floor_plan_data: dict


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    is_favorite: Optional[bool] = None
    floor_plan_data: Optional[dict] = None
    expected_revision: Optional[int] = None
    building_type: Optional[str] = None
    floors: Optional[int] = None
    plot_width: Optional[float] = None
    plot_length: Optional[float] = None
    prompt: Optional[str] = None


class ProjectRestore(BaseModel):
    expected_revision: Optional[int] = None


def _owned_project(db: Session, project_id: str, current_user: User) -> Project:
    project = db.query(Project).filter(Project.project_id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _project_dict(project: Project) -> dict:
    return {
        "id": project.id,
        "project_id": project.project_id,
        "user_id": project.user_id,
        "title": project.title,
        "building_type": project.building_type,
        "floors": project.floors,
        "plot_width": project.plot_width,
        "plot_length": project.plot_length,
        "prompt": project.prompt,
        "thumbnail": project.thumbnail,
        "is_favorite": project.is_favorite,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "revision": current_revision(project),
        "floor_plan_data": deepcopy(project.floor_plan_data or {}),
    }


@router.post("/save")
async def save_project(req: ProjectCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project_id = str(uuid.uuid4())[:8]
    create_data = dict(req.floor_plan_data)
    create_data["id"] = project_id
    stored_data, revision, _ = prepare_saved_payload(
        None,
        create_data,
        current_user,
        change_metadata={"action": "create", "title": req.title},
        is_new=True,
        project_id=project_id,
    )
    project = Project(
        project_id=project_id,
        user_id=current_user.id,
        title=req.title,
        building_type=req.building_type,
        floors=req.floors,
        plot_width=req.plot_width,
        plot_length=req.plot_length,
        prompt=req.prompt,
        floor_plan_data=stored_data,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return {
        "message": "Project saved",
        "project_id": project.project_id,
        "id": project.id,
        "revision": revision,
    }


@router.get("/list")
async def list_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    projects = db.query(Project).filter(Project.user_id == current_user.id).order_by(Project.updated_at.desc()).all()
    return [
        {
            "id": p.id,
            "project_id": p.project_id,
            "title": p.title,
            "building_type": p.building_type,
            "floors": p.floors,
            "plot_width": p.plot_width,
            "plot_length": p.plot_length,
            "revision": current_revision(p),
            "created_at": p.created_at,
            "updated_at": p.updated_at,
        }
        for p in projects
    ]


@router.get("/{project_id}")
async def get_project(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return _project_dict(_owned_project(db, project_id, current_user))


@router.put("/{project_id}")
async def update_project(project_id: str, req: ProjectUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project = _owned_project(db, project_id, current_user)
    assert_expected_revision(project, req.expected_revision)
    source_data = deepcopy(project.floor_plan_data or {}) if req.floor_plan_data is None else req.floor_plan_data
    if req.title is not None:
        project.title = req.title
    if req.is_favorite is not None:
        project.is_favorite = req.is_favorite
    if req.building_type is not None:
        project.building_type = req.building_type
    if req.floors is not None:
        project.floors = req.floors
    if req.plot_width is not None:
        project.plot_width = req.plot_width
    if req.plot_length is not None:
        project.plot_length = req.plot_length
    if req.prompt is not None:
        project.prompt = req.prompt

    stored_data, revision, _ = prepare_saved_payload(
        project,
        source_data,
        current_user,
        change_metadata={
            "action": "update",
            "title": req.title,
            "is_favorite": req.is_favorite,
            "floor_plan_data_supplied": req.floor_plan_data is not None,
        },
        expected_revision=req.expected_revision,
    )
    project.floor_plan_data = stored_data
    project.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(project)
    return {
        "message": "Project updated",
        "project_id": project.project_id,
        "revision": revision,
    }


@router.get("/{project_id}/revisions")
async def list_project_revisions(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project = _owned_project(db, project_id, current_user)
    records = revision_history(project)
    return {
        "status": "success",
        "project_id": project_id,
        "current_revision": current_revision(project),
        "revisions": [revision_metadata(record) for record in records],
    }


@router.get("/{project_id}/revisions/{revision}")
async def get_project_revision(project_id: str, revision: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project = _owned_project(db, project_id, current_user)
    snapshot = revision_snapshot(project, revision)
    return {
        "status": "success",
        "project_id": project_id,
        "revision": revision,
        "floor_plan_data": snapshot,
        "cbm": snapshot.get("cbm"),
    }


@router.post("/{project_id}/revisions/{revision}/restore")
async def restore_project_revision(
    project_id: str,
    revision: int,
    req: ProjectRestore,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    project = _owned_project(db, project_id, current_user)
    snapshot = revision_snapshot(project, revision)
    stored_data, new_revision, _ = prepare_saved_payload(
        project,
        snapshot,
        current_user,
        change_metadata={"action": "restore", "restored_revision": revision},
        expected_revision=req.expected_revision,
    )
    project.floor_plan_data = stored_data
    project.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(project)
    return {
        "message": "Revision restored",
        "project_id": project_id,
        "source_revision": revision,
        "revision": new_revision,
    }


@router.post("/{project_id}/duplicate")
async def duplicate_project(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    source = _owned_project(db, project_id, current_user)
    new_project_id = str(uuid.uuid4())[:8]
    duplicate_data = deepcopy(source.floor_plan_data or {})
    duplicate_data["id"] = new_project_id
    stored_data, revision, _ = prepare_saved_payload(
        None,
        duplicate_data,
        current_user,
        change_metadata={"action": "duplicate", "source_project_id": project_id},
        is_new=True,
        project_id=new_project_id,
    )
    project = Project(
        project_id=new_project_id,
        user_id=current_user.id,
        title=f"{source.title} (Copy)",
        building_type=source.building_type,
        floors=source.floors,
        plot_width=source.plot_width,
        plot_length=source.plot_length,
        prompt=source.prompt,
        floor_plan_data=stored_data,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return {
        "message": "Project duplicated",
        "project_id": new_project_id,
        "id": project.id,
        "revision": revision,
    }


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project = _owned_project(db, project_id, current_user)
    db.delete(project)
    db.commit()
    return {"message": "Project deleted"}
