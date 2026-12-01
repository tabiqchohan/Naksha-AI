from __future__ import annotations

from typing import Any, Dict, List, Tuple

from pydantic import BaseModel

from app.models.cbm_schemas import CanonicalBuildingModel, Opening
from app.models.schemas import FloorPlan, GeneratePlanRequest, Plot, Room
from app.services.cbm_adapter import CBMAdapter
from app.services.constraint_engine import (
    GeometryBrief,
    GeometryConstraintError,
    SiteConstraints,
    build_room_constraints,
    build_site_constraints,
    stable_id,
)
from app.services.geometry_validator import GeometryValidator
from app.services.geometry_validation import ArchitecturalValidationResult, ArchitecturalGeometryValidator
from app.services.layout_optimizer import LayoutCandidate, LayoutOptimizer
from app.services.material_estimator import MaterialEstimator

ROOM_COLORS: Dict[str, str] = {
    "master_bedroom": "#3B82F6",
    "bedroom": "#60A5FA",
    "attached_bath": "#14B8A6",
    "powder_room": "#2DD4BF",
    "kitchen": "#F59E0B",
    "living_room": "#8B5CF6",
    "drawing_room": "#A78BFA",
    "dining_room": "#F472B6",
    "corridor": "#64748B",
    "staircase": "#475569",
    "store": "#A3A3A3",
    "shop": "#F59E0B",
    "office": "#3B82F6",
    "parking": "#94A3B8",
}


class GenerationResult(BaseModel):
    cbm: CanonicalBuildingModel
    validation: ArchitecturalValidationResult
    candidate: LayoutCandidate
    site: SiteConstraints
    rejected_count: int


class GeometryEngine:
    @staticmethod
    def _project_id(brief: GeometryBrief) -> str:
        return stable_id(
            "plan",
            brief.plot_width,
            brief.plot_length,
            brief.plot_preset,
            brief.building_type,
            brief.bedrooms,
            brief.bathrooms,
            brief.floors,
            brief.road_facing,
            brief.style,
        )

    @staticmethod
    def _title(brief: GeometryBrief, site: SiteConstraints) -> str:
        label = brief.building_type.upper()
        if brief.floors > 1:
            label = f"G+{brief.floors - 1} {label}"
        return f"NAKSHAI - {label} ({int(site.plot_width)}x{int(site.plot_length)} ft)"

    @staticmethod
    def _legacy_plan(
        brief: GeometryBrief,
        site: SiteConstraints,
        candidate: LayoutCandidate,
        project_id: str,
    ) -> FloorPlan:
        plot = Plot(
            width=site.plot_width,
            length=site.plot_length,
            unit="feet",
            marla_size=site.marla_size,
            total_area_sqft=site.total_area_sqft,
        )
        rooms = [
            Room(
                id=room.key,
                name=room.name,
                type=room.room_type,
                x=room.x,
                y=room.y,
                width=room.width,
                length=room.length,
                sqft=round(room.width * room.length, 2),
                color=ROOM_COLORS.get(room.room_type),
                floor_level=room.floor_level,
            )
            for room in candidate.rooms
        ]
        rooms = GeometryValidator.auto_arrange_furniture(rooms)
        plan = FloorPlan(
            id=project_id,
            title=GeometryEngine._title(brief, site),
            description=brief.prompt,
            plot=plot,
            rooms=rooms,
            warnings=[],
        )
        plan.material_estimate = MaterialEstimator.calculate_estimate(plot, rooms)
        return plan

    @staticmethod
    def _host_wall_for_edge(cbm: CanonicalBuildingModel, room: Any, edge_y: float) -> Any:
        tolerance = 1e-3
        candidates: List[Tuple[float, Any]] = []
        room_start = float(room.x)
        room_end = float(room.x) + float(room.width)
        for wall in cbm.walls:
            if wall.level_id != room.level_id:
                continue
            if abs(wall.start[1] - wall.end[1]) > tolerance:
                continue
            if abs(wall.start[1] - edge_y) > tolerance:
                continue
            axis_start = min(wall.start[0], wall.end[0])
            axis_end = max(wall.start[0], wall.end[0])
            if min(room_end, axis_end) - max(room_start, axis_start) <= tolerance:
                continue
            candidates.append((axis_end - axis_start, wall))
        if not candidates:
            raise GeometryConstraintError(
                f"Room '{room.name}' has no host wall for its opening edge",
                [f"No canonical wall segment found at y={edge_y} for room '{room.name}'."],
            )
        candidates.sort(key=lambda item: (-item[0], item[1].id))
        return candidates[0][1]

    @staticmethod
    def _rebuild_openings(
        cbm: CanonicalBuildingModel,
        candidate: LayoutCandidate,
        project_id: str,
    ) -> None:
        openings: List[Opening] = []
        for room in candidate.rooms:
            for opening_type, edge_y, direction, preferred_width, height, sill, swing in (
                ("door", room.y + room.length, "south", 2.5, 7.0, 0.0, "inward_left"),
                ("window", room.y, "north", 2.0, 4.0, 3.0, None),
            ):
                wall = GeometryEngine._host_wall_for_edge(cbm, room, edge_y)
                axis_end = max(wall.start[0], wall.end[0])
                wall_length = axis_end - min(wall.start[0], wall.end[0])
                width = min(preferred_width, max(0.5, wall_length - 0.5), wall_length)
                offset = (wall_length - width) / 2.0
                legacy: Dict[str, Any] = {
                    "room_name": room.name,
                    "wall": direction,
                    "position": round(offset, 4),
                    "width": round(width, 4),
                    "opening_kind": opening_type,
                }
                if opening_type == "door":
                    legacy["swing"] = swing
                openings.append(
                    Opening(
                        id=stable_id(opening_type, project_id, room.key, direction),
                        wall_id=wall.id,
                        level_id=room.level_id,
                        opening_type=opening_type,
                        offset_from_start=round(offset, 4),
                        width=round(width, 4),
                        height=height,
                        sill_height=sill,
                        swing=swing,
                        metadata={"legacy": legacy},
                    )
                )
        cbm.openings = openings

    @classmethod
    def generate(cls, brief: GeometryBrief) -> GenerationResult:
        site = build_site_constraints(brief)
        specs = build_room_constraints(brief, site)
        project_id = cls._project_id(brief)
        candidate, rejected = LayoutOptimizer.optimize(project_id, site, specs)
        plan = cls._legacy_plan(brief, site, candidate, project_id)
        cbm = CBMAdapter.to_cbm(plan)
        cbm.site.setbacks = dict(site.setbacks)
        cbm.site.orientation = site.orientation
        cbm.site.road_access = dict(site.road_access)
        cls._rebuild_openings(cbm, candidate, project_id)

        validation = ArchitecturalGeometryValidator.validate(cbm, site, specs)
        if not validation.is_valid:
            raise GeometryConstraintError("Generated CBM failed mandatory geometry validation", validation.errors)

        generation_metadata: Dict[str, Any] = {
            "engine": "M2_DETERMINISTIC_GEOMETRY",
            "brief": brief.model_dump(mode="json"),
            "candidate_strategy": candidate.strategy,
            "candidate_score": candidate.score,
            "candidate_warnings": list(candidate.warnings),
            "rejected_candidate_count": len(rejected),
            "rejected_reasons": [
                f"{item.strategy}: {'; '.join(item.errors)}" for item in rejected if item.errors
            ],
        }
        cbm.metadata["generation"] = generation_metadata
        cbm.metadata["validation"] = validation.model_dump(mode="json")
        return GenerationResult(
            cbm=cbm,
            validation=validation,
            candidate=candidate,
            site=site,
            rejected_count=len(rejected),
        )

    @classmethod
    def generate_from_request(cls, request: GeneratePlanRequest) -> GenerationResult:
        brief = GeometryBrief(
            prompt=request.prompt,
            plot_width=request.plot_width or 50.0,
            plot_length=request.plot_length or 60.0,
            plot_preset=request.plot_preset,
            building_type=request.building_type or "house",
            bedrooms=request.bedrooms if request.bedrooms is not None else 3,
            bathrooms=request.bathrooms if request.bathrooms is not None else 2,
            floors=request.floors or 1,
            style=request.style,
            road_facing=request.road_facing or "east",
            llm_provider=request.llm_provider,
            bylaws_pack=request.bylaws_pack,
        )
        return cls.generate(brief)
