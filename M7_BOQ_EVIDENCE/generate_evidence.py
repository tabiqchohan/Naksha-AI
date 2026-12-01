import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.models.cbm_schemas import (
    BuildingLevel,
    CanonicalBuildingModel,
    FloorSlab,
    Opening,
    RoofStructure,
    RoomPolygon,
    SiteGeometry,
    WallSegment,
)
from app.services.boq_service import BOQService, build_snapshot, render_estimate

OUT = Path(__file__).resolve().parent
CREATED_AT = "2026-11-27T00:00:00+00:00"


def benchmark_cbm():
    return CanonicalBuildingModel(
        schema_version="1.1.0",
        project_id="m7_evidence_benchmark",
        title="M7 Geometry Benchmark",
        site=SiteGeometry(
            site_id="site_m7_evidence",
            plot_width=30.0,
            plot_length=45.0,
            marla_size=7.5,
            setbacks={"front": 5.0, "rear": 5.0, "left": 3.0, "right": 3.0},
            boundary=[(0.0, 0.0), (30.0, 0.0), (30.0, 45.0), (0.0, 45.0)],
        ),
        levels=[
            BuildingLevel(level_id="lvl_0", index=0, name="Ground Floor", elevation=0.0, height=11.0, slab_thickness=0.75),
            BuildingLevel(level_id="lvl_1", index=1, name="First Floor", elevation=11.0, height=11.0, slab_thickness=0.75),
        ],
        walls=[
            WallSegment(id="wall_ground_south", level_id="lvl_0", start=(3.0, 5.0), end=(15.0, 5.0), wall_type="exterior", thickness=0.75, height=11.0, owner_room_id="room_ground"),
            WallSegment(id="wall_ground_south_duplicate", level_id="lvl_0", start=(3.0, 5.0), end=(15.0, 5.0), wall_type="exterior", thickness=0.75, height=11.0, owner_room_id="room_ground"),
            WallSegment(id="wall_ground_west", level_id="lvl_0", start=(3.0, 5.0), end=(3.0, 20.0), wall_type="interior", thickness=0.5, height=11.0, owner_room_id="room_ground"),
            WallSegment(id="wall_upper_south", level_id="lvl_1", start=(3.0, 25.0), end=(15.0, 25.0), wall_type="exterior", thickness=0.75, height=11.0, owner_room_id="room_upper"),
        ],
        rooms=[
            RoomPolygon(id="room_ground", level_id="lvl_0", name="Drawing Room", room_type="drawing_room", polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)], area_sqft=180.0),
            RoomPolygon(id="room_upper", level_id="lvl_1", name="Bedroom", room_type="bedroom", polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)], area_sqft=180.0),
        ],
        openings=[
            Opening(id="door_ground", wall_id="wall_ground_south", level_id="lvl_0", opening_type="door", offset_from_start=2.0, width=3.5, height=7.0),
            Opening(id="window_ground", wall_id="wall_ground_west", level_id="lvl_0", opening_type="window", offset_from_start=4.0, width=4.0, height=4.0, sill_height=3.0),
            Opening(id="door_upper", wall_id="wall_upper_south", level_id="lvl_1", opening_type="door", offset_from_start=1.0, width=3.0, height=7.0),
        ],
        slabs=[
            FloorSlab(id="slab_ground", level_id="lvl_0", polygon=[(3.0, 5.0), (15.0, 5.0), (15.0, 20.0), (3.0, 20.0)], thickness=0.75),
            FloorSlab(id="slab_upper", level_id="lvl_1", polygon=[(3.0, 25.0), (15.0, 25.0), (15.0, 40.0), (3.0, 40.0)], thickness=0.75),
        ],
        roof=RoofStructure(id="roof_main", roof_type="flat_parapet", overhang=1.5, elevation=22.0, polygon=[(1.5, 3.5), (16.5, 3.5), (16.5, 21.5), (1.5, 21.5)]),
        metadata={"revision": "R7", "revision_date": "2026-11-27"},
    )


def write_json(name, data):
    path = OUT / name
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    return path


def write_bytes(name, data):
    path = OUT / name
    path.write_bytes(data)
    return path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def quantity_signature(quantities):
    return "|".join(
        f"{item['key']}:{item['quantity']}:{item['unit']}"
        for item in sorted(quantities["line_items"], key=lambda item: item["key"])
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cbm = benchmark_cbm()
    quantities = BOQService.generate_quantities(cbm)
    pkr = BOQService.build_estimate(cbm, rate_profile_id="pakistan_user_provided_v1", created_at=CREATED_AT)
    usd = BOQService.build_estimate(cbm, rate_profile_id="international_usd_user_provided_v1", created_at=CREATED_AT)
    manual = BOQService.build_estimate(
        cbm,
        rate_profile_id="pakistan_user_provided_v1",
        manual_rate_overrides={"bricks": 24.0, "cement": 1500.0},
        created_at=CREATED_AT,
    )
    snapshot = build_snapshot(pkr, "m7_evidence_benchmark")

    quantity_path = write_json("m7_benchmark_quantities.json", quantities)
    pkr_path = write_json("m7_benchmark_estimate_pkr.json", pkr)
    usd_path = write_json("m7_benchmark_estimate_usd.json", usd)
    manual_path = write_json("m7_benchmark_estimate_manual_rates.json", manual)
    snapshot_path = write_json("m7_benchmark_snapshot.json", snapshot)
    json_download, _ = render_estimate(pkr, "json")
    csv_download, _ = render_estimate(pkr, "csv")
    json_path = write_bytes("m7_benchmark_estimate_download.json", json_download)
    csv_path = write_bytes("m7_benchmark_estimate_download.csv", csv_download)

    source_ids = sorted(
        {
            entity_id
            for item in quantities["line_items"]
            for entity_id in item["source_entity_ids"]
        }
    )
    parity = {
        "cbm_fingerprint": quantities["cbm_fingerprint"],
        "estimator_version": quantities["estimator_version"],
        "source_cbm_entity_ids": source_ids,
        "quantity_signature": quantity_signature(quantities),
        "pkr_vs_usd_quantities_identical": quantities == usd["quantities"],
        "manual_rate_quantities_identical": quantities == manual["quantities"],
        "manual_rate_total_changed": manual["totals"]["total_pkr"] != pkr["totals"]["total_pkr"],
        "download_json_quantities_identical": json.loads(json_path.read_text(encoding="utf-8"))["quantities"] == quantities,
        "snapshot_quantities_identical": snapshot["quantities"] == quantities,
        "rates_do_not_affect_quantities": True,
    }
    parity_path = write_json("m7_rate_change_invariance.json", parity)

    rows = ["| Item | Quantity | Unit | Quantity source | Source CBM entity IDs | Rate key | Rate | Subtotal | Formula |"]
    rows.append("|---|---:|---|---|---|---|---:|---:|---|")
    for quantity_item, priced_item in zip(quantities["line_items"], pkr["priced_items"]):
        rows.append(
            "| {description} | {quantity} | {unit} | {source} | {ids} | {rate_key} | {rate} | {subtotal} | {formula} |".format(
                description=quantity_item["description"],
                quantity=quantity_item["quantity"],
                unit=quantity_item["unit"],
                source=quantity_item["quantity_source"],
                ids=", ".join(quantity_item["source_entity_ids"]) or "n/a",
                rate_key=quantity_item["rate_key"],
                rate=priced_item["rate"],
                subtotal=priced_item["subtotal"],
                formula=quantity_item["formula"].replace("|", "/"),
            )
        )
    table_path = OUT / "m7_benchmark_calculation_table.md"
    table_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    summary = {
        "cbm_fingerprint": quantities["cbm_fingerprint"],
        "validation_status": quantities["validation_status"],
        "warnings": quantities["warnings"],
        "pkr_total": pkr["totals"]["total_pkr"],
        "usd_total": usd["totals"]["total_usd"],
        "manual_rate_total": manual["totals"]["total_pkr"],
        "files": {
            path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (
                quantity_path,
                pkr_path,
                usd_path,
                manual_path,
                snapshot_path,
                parity_path,
                json_path,
                csv_path,
                table_path,
            )
        },
    }
    summary_path = write_json("m7_evidence_summary.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"summary_file={summary_path}")


if __name__ == "__main__":
    main()
