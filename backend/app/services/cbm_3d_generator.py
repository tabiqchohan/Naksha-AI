import math
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Tuple

from app.models.cbm_schemas import CanonicalBuildingModel


def _n(value: Any, fallback: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return fallback
    return parsed if math.isfinite(parsed) else fallback


def _r(value: float, places: int = 3) -> float:
    return round(_n(value), places)


def _bounds(points: List[List[float]]) -> Optional[Dict[str, float]]:
    if not points:
        return None
    xs = [point[0] for point in points]
    zs = [point[1] for point in points]
    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_z": min(zs),
        "max_z": max(zs),
        "width": max(xs) - min(xs),
        "depth": max(zs) - min(zs),
    }


def _center(points: List[List[float]]) -> List[float]:
    bounds = _bounds(points)
    if not bounds:
        return [0.0, 0.0]
    return [(bounds["min_x"] + bounds["max_x"]) / 2, (bounds["min_z"] + bounds["max_z"]) / 2]


class CBM3DGenerator:
    @staticmethod
    def generate_3d_scene_payload(cbm: CanonicalBuildingModel) -> Dict[str, Any]:
        if not cbm or not cbm.site:
            raise ValueError("A canonical building model with site geometry is required.")
        plot_width = _n(cbm.site.plot_width)
        plot_length = _n(cbm.site.plot_length)
        if plot_width <= 0 or plot_length <= 0:
            raise ValueError("CBM plot dimensions must be positive.")

        levels_payload = []
        for index, level in enumerate(sorted(cbm.levels or [], key=lambda item: _n(item.index))):
            elevation = _n(level.elevation, index * 11.0)
            height = _n(level.height, 11.0)
            levels_payload.append({
                "level_id": level.level_id,
                "index": _n(level.index, index),
                "name": level.name or f"Level {index + 1}",
                "elevation": _r(elevation),
                "height": _r(height),
                "floor_y": _r(elevation),
                "ceiling_y": _r(elevation + height),
                "slab_thickness": _r(_n(level.slab_thickness, 0.75)),
            })
        if not levels_payload:
            raise ValueError("CBM must contain at least one level.")
        level_by_id = {level["level_id"]: level for level in levels_payload}

        wall_groups: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        for wall in cbm.walls or []:
            start = (_n(wall.start[0]), _n(wall.start[1]))
            end = (_n(wall.end[0]), _n(wall.end[1]))
            if start > end:
                start, end = end, start
            key = wall.shared_wall_id or f"{wall.level_id}|{_r(start[0], 2)},{_r(start[1], 2)}|{_r(end[0], 2)},{_r(end[1], 2)}"
            group = wall_groups.setdefault(key, {
                "id": f"wall:{wall.shared_wall_id}" if wall.shared_wall_id else "",
                "level_id": wall.level_id,
                "start": start,
                "end": end,
                "thickness": _n(wall.thickness, 0.75),
                "height": _n(wall.height, 11.0),
                "wall_type": wall.wall_type,
                "material": wall.material,
                "shared_wall_id": wall.shared_wall_id,
                "source_ids": [],
            })
            group["source_ids"].append(wall.id)
            if not group["id"]:
                group["id"] = "|".join(sorted(group["source_ids"]))
            if wall.wall_type == "exterior" and group["wall_type"] != "exterior":
                group["wall_type"] = wall.wall_type
                group["thickness"] = _n(wall.thickness, 0.75)
                group["height"] = _n(wall.height, 11.0)
                group["material"] = wall.material

        source_wall_map: Dict[str, str] = {}
        for group in wall_groups.values():
            for source_id in group["source_ids"]:
                source_wall_map[source_id] = group["id"]

        walls_payload = []
        for group in wall_groups.values():
            start = [group["start"][0], plot_length - group["start"][1]]
            end = [group["end"][0], plot_length - group["end"][1]]
            dx, dz = end[0] - start[0], end[1] - start[1]
            length = math.hypot(dx, dz)
            if length <= 1e-4:
                raise ValueError(f"Wall '{group['id']}' has zero length.")
            walls_payload.append({
                "id": group["id"],
                "source_ids": list(group["source_ids"]),
                "level_id": group["level_id"],
                "start": [_r(start[0]), _r(start[1])],
                "end": [_r(end[0]), _r(end[1])],
                "midpoint": [_r((start[0] + end[0]) / 2), _r((start[1] + end[1]) / 2)],
                "direction": [_r(dx / length, 5), _r(dz / length, 5)],
                "length": _r(length),
                "angle": _r(-math.atan2(dz, dx), 5),
                "thickness": _r(group["thickness"]),
                "height": _r(group["height"]),
                "wall_type": group["wall_type"],
                "material": group["material"],
                "shared_wall_id": group["shared_wall_id"],
            })
        wall_by_id = {wall["id"]: wall for wall in walls_payload}

        def along(wall: Dict[str, Any], offset: float) -> List[float]:
            return [
                _r(wall["start"][0] + wall["direction"][0] * offset),
                _r(wall["start"][1] + wall["direction"][1] * offset),
            ]

        openings_payload = []
        for opening in cbm.openings or []:
            canonical_wall_id = source_wall_map.get(opening.wall_id, opening.wall_id)
            wall = wall_by_id.get(canonical_wall_id)
            if not wall:
                raise ValueError(f"Opening '{opening.id}' references missing host wall '{opening.wall_id}'.")
            offset = _n(opening.offset_from_start)
            width = _n(opening.width)
            sill = _n(opening.sill_height)
            height = _n(opening.height)
            if offset + width > wall["length"] + 1e-3:
                raise ValueError(f"Opening '{opening.id}' exceeds host wall '{wall['id']}'.")
            if sill + height > wall["height"] + 1e-3:
                raise ValueError(f"Opening '{opening.id}' exceeds host wall height '{wall['id']}'.")
            openings_payload.append({
                "id": opening.id,
                "wall_id": wall["id"],
                "source_wall_id": opening.wall_id,
                "level_id": opening.level_id or wall["level_id"],
                "opening_type": opening.opening_type,
                "offset_from_start": _r(offset),
                "width": _r(width),
                "height": _r(height),
                "sill_height": _r(sill),
                "center": along(wall, offset + width / 2),
                "angle": wall["angle"],
                "frame_y": _r(sill + height / 2),
                "swing": opening.swing,
            })

        wall_segments = []
        for wall in walls_payload:
            spans = sorted(
                [opening for opening in openings_payload if opening["wall_id"] == wall["id"]],
                key=lambda opening: opening["offset_from_start"],
            )
            cursor = 0.0

            def push(start_offset: float, end_offset: float, bottom: float = 0.0, top: Optional[float] = None) -> None:
                nonlocal wall_segments
                top = wall["height"] if top is None else top
                if end_offset - start_offset <= 1e-4 or top - bottom <= 1e-4:
                    return
                wall_segments.append({
                    "id": f"{wall['id']}:segment:{len(wall_segments) + 1}",
                    "wall_id": wall["id"],
                    "level_id": wall["level_id"],
                    "start_offset": _r(start_offset),
                    "end_offset": _r(end_offset),
                    "bottom": _r(bottom),
                    "top": _r(top),
                    "center": along(wall, (start_offset + end_offset) / 2),
                    "angle": wall["angle"],
                    "length": _r(end_offset - start_offset),
                    "height": _r(top - bottom),
                    "wall_type": wall["wall_type"],
                    "material": wall["material"],
                })

            for opening in spans:
                push(cursor, opening["offset_from_start"])
                push(
                    opening["offset_from_start"],
                    opening["offset_from_start"] + opening["width"],
                    0.0,
                    opening["sill_height"],
                )
                push(
                    opening["offset_from_start"],
                    opening["offset_from_start"] + opening["width"],
                    opening["sill_height"] + opening["height"],
                    wall["height"],
                )
                cursor = max(cursor, opening["offset_from_start"] + opening["width"])
            push(cursor, wall["length"])

        rooms_payload = []
        for room in cbm.rooms or []:
            if room.level_id not in level_by_id:
                raise ValueError(f"Room '{room.id}' references invalid level '{room.level_id}'.")
            polygon = [[_r(point[0]), _r(plot_length - _n(point[1]))] for point in room.polygon]
            level = level_by_id[room.level_id]
            rooms_payload.append({
                "id": room.id,
                "level_id": room.level_id,
                "name": room.name,
                "room_type": room.room_type,
                "polygon": polygon,
                "bounds": _bounds(polygon),
                "center": _center(polygon),
                "area_sqft": _r(room.area_sqft),
                "color": room.color,
                "elevation": level["floor_y"],
                "ceiling_height": _r(_n(room.ceiling_height, level["height"])),
            })

        def panel_payload(panels: List[Any], fallback_material: str) -> List[Dict[str, Any]]:
            result = []
            for panel in panels:
                polygon = [[_r(point[0]), _r(plot_length - _n(point[1]))] for point in panel.polygon]
                result.append({
                    "id": panel.id,
                    "level_id": panel.level_id,
                    "polygon": polygon,
                    "bounds": _bounds(polygon),
                    "elevation": level_by_id.get(panel.level_id, {}).get("floor_y", 0.0),
                    "thickness": _r(_n(panel.thickness, 0.5)),
                    "material": panel.material or fallback_material,
                })
            return result

        slabs_payload = panel_payload(list(cbm.slabs or []), "reinforced_concrete")
        ceilings_payload = panel_payload(list(cbm.ceilings or []), "gypsum_board")

        stairs_payload = []
        for stair in cbm.stairs or []:
            if stair.level_id not in level_by_id or stair.target_level_id not in level_by_id:
                raise ValueError(f"Stair '{stair.id}' references an invalid level.")
            start_level = level_by_id[stair.level_id]
            target_level = level_by_id[stair.target_level_id]
            start = [_n(stair.start_point[0]), plot_length - _n(stair.start_point[1])]
            end = [_n(stair.end_point[0]), plot_length - _n(stair.end_point[1])]
            dx, dz = end[0] - start[0], end[1] - start[1]
            run = math.hypot(dx, dz) or _n(stair.run, 12.0)
            riser_count = max(1, int(round(_n(stair.riser_count, 18))))
            total_rise = target_level["floor_y"] - start_level["floor_y"]
            per_step_rise = total_rise / riser_count if abs(total_rise) > 1e-4 else _n(stair.rise) / riser_count
            tread = run / riser_count
            direction = [dx / run, dz / run] if run > 1e-4 else [0.0, 1.0]
            steps = []
            for index in range(riser_count):
                steps.append({
                    "id": f"{stair.id}:step:{index + 1}",
                    "center": [
                        _r(start[0] + direction[0] * tread * (index + 0.5)),
                        _r(start[1] + direction[1] * tread * (index + 0.5)),
                    ],
                    "elevation": _r(start_level["floor_y"] + per_step_rise * (index + 1) - 0.15),
                    "width": _r(_n(stair.width, 3.5)),
                    "depth": _r(tread * 0.9),
                    "angle": _r(-math.atan2(direction[1], direction[0]), 5),
                })
            stairs_payload.append({
                "id": stair.id,
                "level_id": stair.level_id,
                "target_level_id": stair.target_level_id,
                "start": [_r(start[0]), _r(start[1])],
                "end": [_r(end[0]), _r(end[1])],
                "width": _r(_n(stair.width, 3.5)),
                "riser_count": riser_count,
                "rise": _r(per_step_rise),
                "reported_rise": _r(_n(stair.rise, total_rise)),
                "total_rise": _r(total_rise),
                "base_elevation": start_level["floor_y"],
                "top_elevation": target_level["floor_y"],
                "steps": steps,
            })

        source_boundary = list(cbm.site.boundary or [])
        boundary = [[_r(point[0]), _r(plot_length - _n(point[1]))] for point in source_boundary]
        if len(boundary) < 3:
            boundary = [[0.0, 0.0], [_r(plot_width), 0.0], [_r(plot_width), _r(plot_length)], [0.0, _r(plot_length)]]
        site_payload = {
            "site_id": cbm.site.site_id,
            "plot_width": _r(plot_width),
            "plot_length": _r(plot_length),
            "unit": cbm.site.unit or "feet",
            "boundary": boundary,
            "bounds": _bounds(boundary),
            "ground_y": -0.2,
            "plinth": {
                "width": _r(plot_width + 2),
                "depth": _r(plot_length + 2),
                "thickness": 1.2,
                "elevation": 0.0,
            },
        }
        site_payload["center"] = [_r(plot_width / 2), _r(plot_length / 2)]

        top_level = levels_payload[-1]
        roof_source = cbm.roof
        roof_polygon = (
            [[_r(point[0]), _r(plot_length - _n(point[1]))] for point in roof_source.polygon]
            if roof_source and roof_source.polygon and len(roof_source.polygon) >= 3
            else boundary
        )
        roof_payload = {
            "id": roof_source.id if roof_source else f"{cbm.project_id or 'project'}:roof",
            "roof_type": roof_source.roof_type if roof_source else "flat_parapet",
            "overhang": _r(_n(roof_source.overhang, 1.0) if roof_source else 1.0),
            "pitch_angle": _r(_n(roof_source.pitch_angle) if roof_source else 0.0),
            "elevation": _r(_n(roof_source.elevation, top_level["ceiling_y"]) if roof_source else top_level["ceiling_y"]),
            "polygon": roof_polygon,
            "bounds": _bounds(roof_polygon),
            "dimensions": dict(roof_source.dimensions or {}) if roof_source else {},
            "parapet_height": 3.0,
            "source": "cbm" if roof_source else "deterministic_default",
        }
        front_z = min(point[1] for point in boundary)
        exterior_payload = {
            "boundary_walls": [
                {
                    "id": f"{cbm.project_id or 'project'}:boundary:{index + 1}",
                    "start": point,
                    "end": boundary[(index + 1) % len(boundary)],
                    "height": 3.2,
                    "thickness": 0.5,
                }
                for index, point in enumerate(boundary)
            ],
            "gate": {
                "id": f"{cbm.project_id or 'project'}:gate",
                "center": [_r(plot_width / 2), _r(front_z)],
                "width": 10.0,
                "height": 4.5,
                "thickness": 0.4,
            },
            "porch": {
                "id": f"{cbm.project_id or 'project'}:porch",
                "center": [_r(plot_width / 2), _r(front_z + 4)],
                "width": 14.0,
                "depth": 7.0,
                "elevation": levels_payload[0]["floor_y"],
                "thickness": 0.5,
            },
            "facade": {
                "id": f"{cbm.project_id or 'project'}:facade",
                "elevation": levels_payload[0]["floor_y"],
                "top": roof_payload["elevation"],
                "front_z": _r(front_z),
            },
            "source": "deterministic_presentation_default",
        }

        furniture_payload = []
        for room in cbm.rooms or []:
            for item in room.furniture or []:
                width = _n(item.get("width"), 4.0)
                length = _n(item.get("length"), 3.0)
                furniture_payload.append({
                    "id": item.get("id") or f"{room.id}:furniture:{len(furniture_payload) + 1}",
                    "level_id": room.level_id,
                    "room_id": room.id,
                    "type": item.get("type") or "generic",
                    "center": [
                        _r(_n(item.get("x")) + width / 2),
                        _r(plot_length - (_n(item.get("y")) + length / 2)),
                    ],
                    "width": _r(width),
                    "depth": _r(length),
                    "height": _r(_n(item.get("height"), 2.5)),
                })

        issues = []
        wall_ids = {wall["id"] for wall in walls_payload}
        level_ids = set(level_by_id)
        for opening in openings_payload:
            if opening["wall_id"] not in wall_ids:
                issues.append(f"Opening '{opening['id']}' has no canonical host wall.")
            if opening["level_id"] not in level_ids:
                issues.append(f"Opening '{opening['id']}' has invalid level ownership.")
        for stair in stairs_payload:
            if stair["level_id"] not in level_ids or stair["target_level_id"] not in level_ids:
                issues.append(f"Stair '{stair['id']}' references an invalid level.")
        if len(rooms_payload) != len(cbm.rooms or []):
            issues.append("Room geometry count does not match CBM.")
        if len(openings_payload) != len(cbm.openings or []):
            issues.append("Opening geometry count does not match CBM.")
        if issues:
            raise ValueError(" ".join(issues))

        return {
            "schema": "nakshai.scene.v1",
            "project_id": cbm.project_id,
            "title": cbm.title or "Building",
            "units": "feet",
            "coordinate_system": "x_east_y_up_z_south",
            "site": site_payload,
            "levels": levels_payload,
            "rooms": rooms_payload,
            "walls": walls_payload,
            "wall_segments": wall_segments,
            "openings": openings_payload,
            "slabs": slabs_payload,
            "ceilings": ceilings_payload,
            "stairs": stairs_payload,
            "furniture": furniture_payload,
            "roof": roof_payload,
            "exterior": exterior_payload,
            "counts": {
                "levels": len(levels_payload),
                "rooms": len(rooms_payload),
                "walls": len(walls_payload),
                "source_walls": len(cbm.walls or []),
                "wall_segments": len(wall_segments),
                "openings": len(openings_payload),
                "slabs": len(slabs_payload),
                "ceilings": len(ceilings_payload),
                "stairs": len(stairs_payload),
                "furniture": len(furniture_payload),
            },
            "validation": {"valid": True, "issues": []},
        }
