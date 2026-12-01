from fastapi import APIRouter, HTTPException, Response, Depends
from sqlalchemy.orm import Session
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
import hashlib
import json
import uuid
from app.models.schemas import FloorPlan, GeneratePlanRequest, CostCalculationRequest, MaterialEstimate, Plot
from app.services.ai_engine import AIEngine
from app.services.ai_orchestration import AIOrchestrationError
from app.services.constraint_engine import GeometryConstraintError
from app.services.material_estimator import MaterialEstimator
from app.services.geometry_validator import GeometryValidator
from app.services.geometry_validation import ArchitecturalGeometryValidator
from app.services.export_service import ExportService
from app.services.bylaws_engine import BylawsEngine
from app.services.design_advisor import DesignAdvisor
from app.models.cbm_schemas import CanonicalBuildingModel
from app.services.cbm_adapter import CBMAdapter
from app.services.architectural_drawing_service import ArchitecturalDrawingService
from app.services.boq_service import BOQService, build_snapshot, render_estimate
from app.models.boq_schemas import EstimateRequest
from app.auth.dependencies import check_credits, get_optional_user, get_current_active_user
from app.database import get_db
from app.models.project_models import Project
from app.services import operational_monitoring as ops
from app.models.user_models import User
from app.services.credit_service import CreditService

router = APIRouter(prefix="/plans", tags=["Floor Plans"])


class LayoutSuggestionRequest(BaseModel):
    plot_width: float
    plot_length: float
    building_type: Optional[str] = "house"
    floors: Optional[int] = 1
    style: Optional[str] = "modern"


class LayoutSuggestionResponse(BaseModel):
    suggestions: List[dict]
    recommended: dict
    analysis: str


class RecalculateRequest(BaseModel):
    plan: FloorPlan
    rate_per_sqft_pkr: Optional[float] = None
    bylaws_pack: Optional[str] = None


class VariantsRequest(BaseModel):
    base: GeneratePlanRequest
    count: Optional[int] = 3
    idempotency_key: Optional[str] = None


def _require_valid_cbm(cbm: CanonicalBuildingModel) -> None:
    errors = CBMAdapter.validate_cbm(cbm)
    if errors:
        ops.record_validation_failure("cbm", "cbm_validation")
        raise HTTPException(status_code=400, detail={"errors": errors})


def _cbm_from_export_payload(payload: Dict[str, Any]) -> CanonicalBuildingModel:
    if not isinstance(payload, dict):
        ops.record_validation_failure("cbm", "export_payload")
        raise HTTPException(status_code=422, detail="Export payload must be an object.")
    if payload.get("cbm") is not None:
        try:
            cbm = CanonicalBuildingModel.model_validate(payload["cbm"])
        except Exception as exc:
            ops.record_validation_failure("cbm", "export_payload")
            raise HTTPException(status_code=400, detail=f"Malformed CBM payload: {str(exc)}") from exc
    else:
        try:
            plan = FloorPlan.model_validate(payload)
        except Exception as exc:
            ops.record_validation_failure("plan", "export_payload")
            raise HTTPException(status_code=422, detail=f"Malformed plan payload: {str(exc)}") from exc
        cbm = CBMAdapter.to_cbm(plan)
    _require_valid_cbm(cbm)
    return cbm


def _project_metadata_for_export(
    db: Session,
    current_user: User,
    project_id: str,
) -> Dict[str, Any]:
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if project and project.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access forbidden: unauthorized project access")
    if not project:
        return {}
    return {
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


def _owned_project(db: Session, current_user: User, project_id: str, required: bool = False) -> Optional[Project]:
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if project and project.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access forbidden: unauthorized project access")
    if not project and required:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _authorize_project_reference(db: Session, current_user: Optional[User], project_id: Optional[str]) -> Optional[Project]:
    if not project_id:
        return None
    project = db.query(Project).filter(Project.project_id == project_id).first()
    if not project:
        return None
    if current_user is None:
        raise HTTPException(status_code=401, detail="Authentication is required for saved project access")
    if project.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access forbidden: unauthorized project access")
    return project


def _estimate_request_from_payload(payload: Dict[str, Any]) -> EstimateRequest:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="Estimate payload must be an object.")
    try:
        if payload.get("cbm") is not None:
            request = EstimateRequest.model_validate(payload)
        else:
            request = EstimateRequest.model_validate(
                {
                    "cbm": payload,
                    "assumptions": payload.get("assumptions"),
                    "rate_profile": payload.get("rate_profile"),
                    "rate_profile_id": payload.get("rate_profile_id"),
                    "manual_rate_overrides": payload.get("manual_rate_overrides", {}),
                    "project_id": payload.get("project_id"),
                    "save_snapshot": payload.get("save_snapshot", False),
                }
            )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Malformed estimate payload: {str(exc)}") from exc
    request.project_id = request.project_id or request.cbm.project_id
    errors = CBMAdapter.validate_cbm(request.cbm)
    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return request


def _enrich_plan(plan: FloorPlan, bylaws_pack: Optional[str] = None) -> FloorPlan:
    if not plan.material_estimate and plan.cbm:
        try:
            cbm = CBMAdapter.deserialize(plan.cbm)
            estimate = BOQService.generate_boq(cbm)
            plan.material_estimate = MaterialEstimate.model_validate(estimate["material_estimate"])
        except Exception:
            plan.material_estimate = MaterialEstimator.calculate_estimate(plan.plot, plan.rooms)
    elif not plan.material_estimate:
        plan.material_estimate = MaterialEstimator.calculate_estimate(plan.plot, plan.rooms)
    plan.bylaws_report = BylawsEngine.evaluate(plan, bylaws_pack).model_dump()
    plan.vastu_report = DesignAdvisor.vastu_report(plan).model_dump()
    plan.impact_summary = DesignAdvisor.impact_summary(plan)
    plan.disclaimer = "AI-generated concept. Verify dimensions/bylaws with licensed architect/engineer and local authority before construction."
    return plan


def _generation_idempotency_key(request: GeneratePlanRequest, operation_type: str) -> str:
    provided = getattr(request, "idempotency_key", None)
    if provided and str(provided).strip():
        return str(provided).strip()
    return f"auto_{operation_type}_{uuid.uuid4().hex}"


@router.post("/generate", response_model=FloorPlan)
async def generate_plan(request: GeneratePlanRequest, db: Session = Depends(get_db), current_user: User = Depends(check_credits)):
    payload = request.model_dump(exclude={"idempotency_key"}, mode="json")
    idempotency_key = _generation_idempotency_key(request, "plan_generation")
    usage = None
    ops.record_generation_attempt("plan_generation")
    try:
        usage = CreditService.reserve_credits(
            user=current_user,
            operation_type="plan_generation",
            idempotency_key=idempotency_key,
            db=db,
            project_id=None,
            payload=payload,
        )
        if usage.status == "completed":
            raise HTTPException(status_code=409, detail="Duplicate generation request already completed. Use a new idempotency key.")
        plan = await AIEngine.generate_floor_plan(request)
        _enrich_plan(plan, getattr(request, "bylaws_pack", None))
        current_user.total_generations = (current_user.total_generations or 0) + 1
        from app.models.monetization_models import CreditUsage
        usage_row = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
        if usage_row and usage_row.status == "reserved":
            usage_row.status = "completed"
        db.commit()
        db.refresh(current_user)
        ops.record_generation_success("plan_generation")
        return plan
    except HTTPException as e:
        db.rollback()
        ops.record_generation_failure(f"http_{e.status_code}", "plan_generation")
        if usage and usage.status == "reserved" and e.status_code >= 500:
            CreditService.release_reservation(idempotency_key, f"http_{e.status_code}", db)
        raise
    except (GeometryConstraintError, AIOrchestrationError) as e:
        db.rollback()
        category = "geometry_constraint" if isinstance(e, GeometryConstraintError) else "ai_orchestration"
        ops.record_validation_failure(category, "plan_generation")
        ops.record_generation_failure("validation_error", "plan_generation")
        if usage and usage.status == "reserved":
            CreditService.release_reservation(idempotency_key, "generation_validation_error", db)
        if isinstance(e, GeometryConstraintError):
            raise HTTPException(status_code=400, detail={"errors": e.reasons})
        raise HTTPException(status_code=e.status_code, detail=e.detail())
    except Exception:
        db.rollback()
        ops.record_generation_failure("unhandled", "plan_generation")
        if usage and usage.status == "reserved":
            CreditService.release_reservation(idempotency_key, "generation_failed", db)
        raise HTTPException(status_code=500, detail="Generation failed. Please retry.")


@router.post("/generate-variants")
async def generate_variants(req: VariantsRequest, db: Session = Depends(get_db), current_user: User = Depends(check_credits)):
    count = max(1, min(req.count or 3, 3))
    styles = ["modern", "minimalist", "classical"]
    base_payload = req.base.model_dump(exclude={"idempotency_key"}, mode="json")
    idempotency_key = getattr(req, "idempotency_key", None) or getattr(req.base, "idempotency_key", None)
    if not idempotency_key or not str(idempotency_key).strip():
        idempotency_key = f"auto_plan_variants_{hashlib.sha256(json.dumps({'base': base_payload, 'count': count}, sort_keys=True, default=str).encode()).hexdigest()}"
    idempotency_key = str(idempotency_key).strip()
    usage = None
    ops.record_generation_attempt("plan_variants")
    try:
        usage = CreditService.reserve_credits(
            user=current_user,
            operation_type="plan_generation",
            idempotency_key=idempotency_key,
            db=db,
            project_id=None,
            payload={"base": base_payload, "count": count, "operation": "generate_variants"},
        )
        if usage.status == "completed":
            raise HTTPException(status_code=409, detail="Duplicate variants request already completed. Use a new idempotency key.")
        variants = []
        for i in range(count):
            base = req.base
            variant_req = base.model_copy(update={"style": styles[i % len(styles)], "bedrooms": max(1, (base.bedrooms or 3) + (i - 1 if i else 0))})
            plan = await AIEngine.generate_floor_plan(variant_req)
            plan.title = f"{plan.title} - Option {chr(65+i)}"
            _enrich_plan(plan, getattr(base, "bylaws_pack", None))
            variants.append(plan.model_dump())
        current_user.total_generations = (current_user.total_generations or 0) + 1
        from app.models.monetization_models import CreditUsage
        usage_row = db.query(CreditUsage).filter_by(idempotency_key=idempotency_key).first()
        if usage_row and usage_row.status == "reserved":
            usage_row.status = "completed"
        db.commit()
        db.refresh(current_user)
        ops.record_generation_success("plan_variants")
        return {"variants": variants, "compare": DesignAdvisor.compare_variants(variants)}
    except HTTPException as e:
        db.rollback()
        ops.record_generation_failure(f"http_{e.status_code}", "plan_variants")
        if usage and usage.status == "reserved" and e.status_code >= 500:
            CreditService.release_reservation(idempotency_key, f"http_{e.status_code}", db)
        raise
    except (GeometryConstraintError, AIOrchestrationError) as e:
        db.rollback()
        category = "geometry_constraint" if isinstance(e, GeometryConstraintError) else "ai_orchestration"
        ops.record_validation_failure(category, "plan_variants")
        ops.record_generation_failure("validation_error", "plan_variants")
        if usage and usage.status == "reserved":
            CreditService.release_reservation(idempotency_key, "generation_validation_error", db)
        if isinstance(e, GeometryConstraintError):
            raise HTTPException(status_code=400, detail={"errors": e.reasons})
        raise HTTPException(status_code=e.status_code, detail=e.detail())
    except Exception:
        db.rollback()
        ops.record_generation_failure("unhandled", "plan_variants")
        if usage and usage.status == "reserved":
            CreditService.release_reservation(idempotency_key, "generation_failed", db)
        raise HTTPException(status_code=500, detail="Generation failed. Please retry.")


@router.post("/suggest", response_model=LayoutSuggestionResponse)
async def suggest_layout(req: LayoutSuggestionRequest):
    try:
        area_sqft = req.plot_width * req.plot_length
        area_marla = area_sqft / 272.25
        suggestions = []
        if req.building_type == "house":
            if area_marla <= 3:
                suggestions = [{"id":"opt1","title":"2 Bed Compact Home","rooms":["2 Bedrooms","1 Bath","Living","Kitchen"],"coverage":"75%","bedrooms":2,"baths":1,"parking":False,"description":"Efficient layout for small family"},{"id":"opt2","title":"3 Bed Smart Layout","rooms":["3 Bedrooms","2 Baths","Drawing","Kitchen"],"coverage":"80%","bedrooms":3,"baths":2,"parking":False,"description":"Maximize space with open plan"}]
            elif area_marla <= 5:
                suggestions = [{"id":"opt1","title":"3 Bed Modern Home","rooms":["3 Bedrooms","3 Baths","Drawing","Dining","Kitchen","Store"],"coverage":"82%","bedrooms":3,"baths":3,"parking":True,"description":"Perfect for nuclear family with parking"},{"id":"opt2","title":"4 Bed Family Home","rooms":["4 Bedrooms","4 Baths","Drawing","Living","Kitchen","Store"],"coverage":"85%","bedrooms":4,"baths":4,"parking":True,"description":"Spacious layout for joint family"}]
            elif area_marla <= 10:
                suggestions = [{"id":"opt1","title":"4 Bed Luxury Villa","rooms":["4 Bedrooms","5 Baths","Drawing","Dining","Lounge","Kitchen","Garage"],"coverage":"80%","bedrooms":4,"baths":5,"parking":True,"description":"Luxurious with ample space"},{"id":"opt2","title":"5 Bed Mansion Style","rooms":["5 Bedrooms","6 Baths","Drawing","Dining","TV Lounge","Kitchen","Servant Room"],"coverage":"82%","bedrooms":5,"baths":6,"parking":True,"description":"Grand design for large family"}]
            else:
                suggestions = [{"id":"opt1","title":"6 Bed Estate Home","rooms":["6 Bedrooms","7 Baths","Multiple Lounges","Kitchen","Servant Quarters","Garage"],"coverage":"78%","bedrooms":6,"baths":7,"parking":True,"description":"Palatial design with all amenities"}]
        elif req.building_type == "plaza":
            suggestions = [{"id":"opt1","title":"Ground + First Floor Plaza","rooms":["Ground Shops","First Floor Offices","Staircase","Washrooms"],"coverage":"90%","shops":6,"offices":4,"parking":True,"description":"Ideal for commercial rental income"}]
        elif req.building_type == "shop":
            suggestions = [{"id":"opt1","title":"Single Shop Unit","rooms":["Shop Floor","Storage","Toilet"],"coverage":"85%","bedrooms":0,"baths":1,"parking":False,"description":"Simple retail space"}]
        else:
            suggestions = [{"id":"opt1","title":"Standard Layout","rooms":["Living","Kitchen","Bedrooms","Baths"],"coverage":"80%","bedrooms":3,"baths":2,"parking":True,"description":"Flexible layout"}]
        recommended = suggestions[0] if suggestions else {}
        analysis = f"For {req.plot_width}x{req.plot_length} ft ({area_marla:.1f} Marla), {req.building_type} with {req.floors} floor(s): {recommended.get('title','custom layout')}."
        return LayoutSuggestionResponse(suggestions=suggestions, recommended=recommended, analysis=analysis)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/calculate-cost", response_model=MaterialEstimate)
async def calculate_material_cost(req: CostCalculationRequest):
    plot = Plot(width=req.plot_width, length=req.plot_length, unit="feet")
    return MaterialEstimator.calculate_estimate(plot, req.rooms, rate_per_sqft=req.rate_per_sqft_pkr)


@router.post("/recalculate", response_model=FloorPlan)
async def recalculate_plan(req: RecalculateRequest):
    plan = req.plan
    rooms, warnings = GeometryValidator.validate_and_correct_layout(plan.plot, plan.rooms)
    plan.rooms = rooms
    plan.warnings = warnings
    if plan.cbm:
        try:
            cbm = CBMAdapter.deserialize(plan.cbm)
            estimate = BOQService.generate_boq(cbm)
            plan.material_estimate = MaterialEstimate.model_validate(estimate["material_estimate"])
            plan.material_estimate.rate_per_sqft_pkr = req.rate_per_sqft_pkr or 3200.0
        except Exception:
            plan.material_estimate = MaterialEstimator.calculate_estimate(plan.plot, rooms, rate_per_sqft=req.rate_per_sqft_pkr or 3200.0)
    else:
        plan.material_estimate = MaterialEstimator.calculate_estimate(plan.plot, rooms, rate_per_sqft=req.rate_per_sqft_pkr or 3200.0)
    return _enrich_plan(plan, req.bylaws_pack)


@router.post("/validate-layout")
async def validate_layout(plan: FloorPlan, bylaws_pack: Optional[str] = None):
    rooms, warnings = GeometryValidator.validate_and_correct_layout(plan.plot, plan.rooms)
    plan.rooms = rooms
    plan.warnings = warnings
    plan.material_estimate = MaterialEstimator.calculate_estimate(plan.plot, rooms)
    _enrich_plan(plan, bylaws_pack)
    return plan


@router.get("/bylaws-packs")
async def get_bylaws_packs():
    return {"packs": BylawsEngine.packs()}


@router.post("/export-pdf")
async def export_blueprint_pdf(plan: FloorPlan, bylaws_pack: Optional[str] = None, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    try:
        _enrich_plan(plan, bylaws_pack)
        is_paid = bool(current_user and (getattr(current_user, 'plan_type', None) and str(getattr(current_user.plan_type, 'value', current_user.plan_type)) in ['pro','enterprise']))
        pdf_bytes = ExportService.generate_blueprint_pdf(plan, add_watermark=not is_paid)
        return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=nakshai_{plan.id}.pdf"})
    except Exception as e:
        ops.record_export_failure("plan_pdf", "error")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.post("/export-dxf")
async def export_blueprint_dxf(plan: FloorPlan, bylaws_pack: Optional[str] = None, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    try:
        _enrich_plan(plan, bylaws_pack)
        is_paid = bool(current_user and (getattr(current_user, 'plan_type', None) and str(getattr(current_user.plan_type, 'value', current_user.plan_type)) in ['pro','enterprise']))
        dxf_bytes = ExportService.generate_dxf(plan, add_watermark=not is_paid)
        return Response(content=dxf_bytes, media_type="application/dxf", headers={"Content-Disposition": f"attachment; filename=nakshai_{plan.id}.dxf"})
    except Exception as e:
        ops.record_export_failure("plan_dxf", "error")
        raise HTTPException(status_code=500, detail=f"DXF generation failed: {str(e)}")


@router.post("/cbm-drawings")
async def get_cbm_drawings(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm = _cbm_from_export_payload(payload)
        metadata = _project_metadata_for_export(db, current_user, cbm.project_id)
        return {
            "status": "success",
            "drawings": ArchitecturalDrawingService.generate_drawings_payload(cbm, metadata),
        }
    except HTTPException:
        raise
    except Exception as e:
        ops.record_export_failure("cbm_drawings", "error")
        raise HTTPException(status_code=500, detail=f"CBM drawings generation failed: {str(e)}")


@router.post("/cbm-export-pdf")
async def export_cbm_pdf(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm = _cbm_from_export_payload(payload)
        metadata = _project_metadata_for_export(db, current_user, cbm.project_id)
        is_paid = bool(getattr(current_user, 'plan_type', None) and str(getattr(current_user.plan_type, 'value', current_user.plan_type)) in ['pro','enterprise'])
        pdf_bytes = ArchitecturalDrawingService.generate_architectural_pdf(cbm, add_watermark=not is_paid, project_metadata=metadata)
        return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=nakshai_architectural_{cbm.project_id}.pdf"})
    except HTTPException:
        raise
    except Exception as e:
        ops.record_export_failure("cbm_pdf", "error")
        raise HTTPException(status_code=500, detail=f"CBM PDF export failed: {str(e)}")


@router.post("/cbm-export-dxf")
async def export_cbm_dxf(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm = _cbm_from_export_payload(payload)
        metadata = _project_metadata_for_export(db, current_user, cbm.project_id)
        is_paid = bool(getattr(current_user, 'plan_type', None) and str(getattr(current_user.plan_type, 'value', current_user.plan_type)) in ['pro','enterprise'])
        dxf_bytes = ArchitecturalDrawingService.generate_dxf(cbm, add_watermark=not is_paid, project_metadata=metadata)
        return Response(content=dxf_bytes, media_type="application/dxf", headers={"Content-Disposition": f"attachment; filename=nakshai_architectural_{cbm.project_id}.dxf"})
    except HTTPException:
        raise
    except Exception as e:
        ops.record_export_failure("cbm_dxf", "error")
        raise HTTPException(status_code=500, detail=f"CBM DXF export failed: {str(e)}")


@router.post("/cbm-export-image")
async def export_cbm_image(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm = _cbm_from_export_payload(payload)
        metadata = _project_metadata_for_export(db, current_user, cbm.project_id)
        is_paid = bool(getattr(current_user, 'plan_type', None) and str(getattr(current_user.plan_type, 'value', current_user.plan_type)) in ['pro','enterprise'])
        image_bytes = ArchitecturalDrawingService.generate_drawing_image(cbm, add_watermark=not is_paid, project_metadata=metadata)
        return Response(content=image_bytes, media_type="image/png", headers={"Content-Disposition": f"attachment; filename=nakshai_architectural_{cbm.project_id}.png"})
    except HTTPException:
        raise
    except Exception as e:
        ops.record_export_failure("cbm_image", "error")
        raise HTTPException(status_code=500, detail=f"CBM image export failed: {str(e)}")


@router.post("/cbm-export-project")
async def export_cbm_project(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm = _cbm_from_export_payload(payload)
        metadata = _project_metadata_for_export(db, current_user, cbm.project_id)
        project_bytes = ArchitecturalDrawingService.generate_project_export(cbm, metadata)
        return Response(content=project_bytes, media_type="application/json", headers={"Content-Disposition": f"attachment; filename=nakshai_project_{cbm.project_id}.json"})
    except HTTPException:
        raise
    except Exception as e:
        ops.record_export_failure("cbm_project", "error")
        raise HTTPException(status_code=500, detail=f"CBM project export failed: {str(e)}")


@router.post("/cbm-update")
async def update_cbm(cbm: CanonicalBuildingModel, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        _authorize_project_reference(db, current_user, cbm.project_id)
        _require_valid_cbm(cbm)
        floor_plan = CBMAdapter.from_cbm(cbm)
        canonical = BOQService.generate_boq(cbm)
        estimate = MaterialEstimate.model_validate(canonical["material_estimate"])

        return {
            "status": "success",
            "warnings": canonical["warnings"],
            "cbm": CBMAdapter.serialize(cbm),
            "floor_plan": floor_plan.model_dump(mode="json"),
            "material_estimate": estimate.model_dump(mode="json"),
            "boq_estimate": canonical,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM update synchronization failed: {str(e)}")


@router.post("/cbm-validate")
async def validate_cbm_for_editor(payload: dict, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    try:
        cbm_payload = payload.get("cbm", payload)
        cbm = CBMAdapter.deserialize(cbm_payload)
        _authorize_project_reference(db, current_user, cbm.project_id)

        result = ArchitecturalGeometryValidator.validate(cbm)
        response = result.model_dump(mode="json")
        response["status"] = "success" if result.is_valid else "invalid"
        response["cbm"] = CBMAdapter.serialize(cbm)
        return response
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM validation failed: {str(e)}")


@router.post("/cbm-estimate")
async def generate_cbm_estimate(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    try:
        request = _estimate_request_from_payload(payload)
        project = _authorize_project_reference(db, current_user, request.project_id)
        created_at = None
        if request.save_snapshot:
            if not current_user:
                raise HTTPException(status_code=401, detail="Authentication is required to save estimate versions.")
            project = _owned_project(db, current_user, request.project_id, required=True)
            created_at = project.updated_at.isoformat() if project.updated_at else None
        estimate = BOQService.build_estimate(
            request.cbm,
            assumptions=request.assumptions,
            rate_profile=request.rate_profile,
            rate_profile_id=request.rate_profile_id,
            manual_rate_overrides=request.manual_rate_overrides,
            created_at=created_at,
        )
        response = {
            "status": "success",
            "estimate": estimate,
            "boq": estimate,
            "material_estimate": estimate["material_estimate"],
        }
        if request.save_snapshot and project:
            snapshot = build_snapshot(estimate, request.project_id)
            project_data = dict(project.floor_plan_data or {})
            versions = list(project_data.get("boq_versions") or [])
            versions.append(snapshot)
            project_data["boq_versions"] = versions
            project_data["boq_estimate"] = estimate
            project.floor_plan_data = project_data
            db.commit()
            response["snapshot"] = snapshot
            response["version_count"] = len(versions)
        return response
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM estimate generation failed: {str(e)}")


@router.get("/cbm-estimate-versions")
async def list_cbm_estimate_versions(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    project = _owned_project(db, current_user, project_id, required=True)
    versions = list((project.floor_plan_data or {}).get("boq_versions") or [])
    versions.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return {"status": "success", "project_id": project_id, "versions": versions}


@router.post("/cbm-estimate-download")
async def download_cbm_estimate(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    try:
        export_format = str(payload.get("format", "json"))
        request_payload = {key: value for key, value in payload.items() if key != "format"}
        request = _estimate_request_from_payload(request_payload)
        _authorize_project_reference(db, current_user, request.project_id)
        estimate = BOQService.build_estimate(
            request.cbm,
            assumptions=request.assumptions,
            rate_profile=request.rate_profile,
            rate_profile_id=request.rate_profile_id,
            manual_rate_overrides=request.manual_rate_overrides,
        )
        content, media_type = render_estimate(estimate, export_format)
        filename = f"nakshai_boq_{request.project_id}.{export_format.lower()}"
        return Response(content=content, media_type=media_type, headers={"Content-Disposition": f"attachment; filename={filename}"})
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM estimate download failed: {str(e)}")


@router.post("/cbm-boq")
async def generate_cbm_boq(payload: Dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        request = _estimate_request_from_payload(payload)
        _owned_project(db, current_user, request.project_id)
        estimate = BOQService.build_estimate(
            request.cbm,
            assumptions=request.assumptions,
            rate_profile=request.rate_profile,
            rate_profile_id=request.rate_profile_id,
            manual_rate_overrides=request.manual_rate_overrides,
        )
        return {
            "status": "success",
            "boq": estimate,
            "estimate": estimate,
            "material_estimate": estimate["material_estimate"],
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM BOQ generation failed: {str(e)}")


@router.post("/cbm-compliance")
async def evaluate_cbm_compliance(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    try:
        cbm_data = payload.get("cbm")
        pack_id = payload.get("pack_id", "pakistan_generic")
        if not cbm_data:
            raise HTTPException(status_code=400, detail="Missing cbm payload")

        cbm = CBMAdapter.deserialize(cbm_data)
        _authorize_project_reference(db, current_user, cbm.project_id)
        _require_valid_cbm(cbm)

        report = BylawsEngine.evaluate_cbm(cbm, pack_id)
        return {"status": "success", "compliance_report": report}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CBM compliance evaluation failed: {str(e)}")


@router.get("/bylaws/packs")
async def get_bylaws_packs():
    return {"status": "success", "packs": BylawsEngine.packs()}


@router.get("/bylaws/jurisdictions")
async def get_bylaw_jurisdictions():
    return {"status": "success", "jurisdictions": BylawsEngine.jurisdictions()}





@router.get("/presets")
async def get_plot_presets():
    from app.services.ai_engine import PLOT_PRESETS
    return {"presets": PLOT_PRESETS, "building_types": ["house", "plaza", "shop", "warehouse", "duplex"], "styles": ["modern", "classical", "minimalist"]}
