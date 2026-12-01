from typing import Any, Dict

from app.models.schemas import FloorPlan, GeneratePlanRequest
from app.services.ai_orchestration import RequirementsInterpreter
from app.services.cbm_adapter import CBMAdapter
from app.services.constraint_engine import PLOT_PRESETS
from app.services.geometry_engine import GeometryEngine


class AIEngine:
    PLOT_PRESETS = PLOT_PRESETS

    @classmethod
    async def generate_floor_plan(cls, req: GeneratePlanRequest) -> FloorPlan:
        interpretation = await RequirementsInterpreter().interpret(req)
        brief = interpretation.brief
        geometry_brief = brief.to_geometry_brief(
            style=req.style,
            bylaws_pack=req.bylaws_pack,
        )
        result = GeometryEngine.generate(geometry_brief)

        orchestration: Dict[str, Any] = interpretation.model_dump(mode="json")
        result.cbm.metadata["orchestration"] = orchestration
        result.cbm.metadata["generation"]["interpretation_source"] = interpretation.source.value

        plan = CBMAdapter.from_cbm(result.cbm)
        plan.cbm = CBMAdapter.serialize(result.cbm)
        plan.request_id = interpretation.request_id
        plan.orchestration = orchestration
        plan.warnings.extend(result.validation.warnings)
        plan.warnings.extend(interpretation.warnings)
        plan.warnings.append(
            f"M3 requirements interpreted by {interpretation.source.value} "
            f"for request {interpretation.request_id}."
        )
        plan.warnings.append(
            f"M2 geometry validation passed with score {result.validation.score:.1f} "
            f"using candidate '{result.candidate.strategy}'."
        )
        return plan
