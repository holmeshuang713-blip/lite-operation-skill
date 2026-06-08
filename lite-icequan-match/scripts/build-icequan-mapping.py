#!/usr/bin/env python3
"""Build icequan mapping plan from 2d machine catalog + Lite catalog + product CSV."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXPORTS = REPO_ROOT / "exports"

# SQ001 machine item -> Lite sweetness label
SQ001_MAP = {
    "SI0001": "100%（默认）",
    "SI0002": "120%",
    "SI0003": "30%",
    "SI0004": "50%",
    "SI0005": "0%",
    "SI0006": "70%",
}

# SQ002: (lite group name candidates, lite item label)
SQ002_MAP = {
    "SI0008": (["温度（冷）", "温度（热饮）", "温度（热）"], "去冰"),
    "SI0018": (["温度（冷）", "温度（热饮）", "温度（热）"], "加冰（默认）"),
    "SI0009": (["温度（热）", "温度（热饮）"], "热"),
    "SI0010": (["温度（热）", "温度（热饮）"], "温"),
}

# SQ004 split
SQ004_MAP = {
    "SI0013": ("茶选项（奶茶）", "绿茶"),
    "SI0014": ("茶选项（奶茶）", "红茶"),
    "SI0015": ("茶选项（新中式）", "Aroma de osmanthus"),
    "SI0016": ("茶选项（新中式）", "Té Bi Luo Chun de magnolia blanca"),
    "SI0017": ("茶选项（新中式）", "Té Dancong"),
}

CSV_FIELDS = [
    "machine_type",
    "machine_number",
    "machine_name",
    "lite_id",
    "lite_name",
    "lite_variant_id",
    "lite_modifier_group",
    "icequan_field",
    "icequan_value",
    "match_method",
    "status",
]


def base_name(obj: Any) -> str:
    if isinstance(obj, dict):
        return (obj.get("_base") or obj.get("es") or "").strip()
    return str(obj or "").strip()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_group_index(modifier_groups: list[dict]) -> dict[str, dict]:
    index: dict[str, dict] = {}
    for g in modifier_groups:
        name = base_name(g.get("name"))
        items = {base_name(it.get("name")): it["id"] for it in g.get("items", [])}
        index[name] = {"id": g["id"], "items": items}
    return index


def load_product_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build_product_plan_rows(product_csv_rows: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for r in product_csv_rows:
        if r.get("status") != "matched" or not r.get("lite_product_id"):
            continue
        spec = r.get("spec_code") or ""
        rows.append(
            {
                "machine_type": "recipe",
                "machine_number": r["machine_number"],
                "machine_name": r["machine_name"],
                "lite_id": r["lite_product_id"],
                "lite_name": r["lite_product_name"],
                "lite_variant_id": r.get("lite_variant_id") or "",
                "lite_modifier_group": "",
                "icequan_field": "product_code",
                "icequan_value": r["icequan_product_code"],
                "match_method": r.get("match_method", "csv"),
                "status": "matched",
            }
        )
        if spec and spec.startswith("SI"):
            rows.append(
                {
                    "machine_type": "recipe",
                    "machine_number": r["machine_number"],
                    "machine_name": r["machine_name"],
                    "lite_id": r["lite_product_id"],
                    "lite_name": r["lite_product_name"],
                    "lite_variant_id": r.get("lite_variant_id") or "",
                    "lite_modifier_group": "",
                    "icequan_field": "spec_code",
                    "icequan_value": r["icequan_spec_code"] or spec,
                    "match_method": r.get("match_method", "csv"),
                    "status": "matched",
                }
            )
    return rows


def build_modifier_plan_rows(groups: dict[str, dict], machine: dict) -> list[dict]:
    rows: list[dict] = []

    def add_row(
        spec_number: str,
        item_number: str,
        item_name: str,
        group_name: str,
        lite_item: str,
        method: str,
    ) -> None:
        g = groups.get(group_name)
        if not g:
            rows.append(
                {
                    "machine_type": "spec-item",
                    "machine_number": item_number,
                    "machine_name": item_name,
                    "lite_id": "",
                    "lite_name": lite_item,
                    "lite_variant_id": "",
                    "lite_modifier_group": group_name,
                    "icequan_field": "code",
                    "icequan_value": item_number,
                    "match_method": method,
                    "status": "empty",
                }
            )
            return
        item_id = g["items"].get(lite_item)
        if not item_id:
            rows.append(
                {
                    "machine_type": "spec-item",
                    "machine_number": item_number,
                    "machine_name": item_name,
                    "lite_id": "",
                    "lite_name": lite_item,
                    "lite_variant_id": "",
                    "lite_modifier_group": group_name,
                    "icequan_field": "code",
                    "icequan_value": item_number,
                    "match_method": method,
                    "status": "empty",
                }
            )
            return
        rows.append(
            {
                "machine_type": "spec-item",
                "machine_number": item_number,
                "machine_name": item_name,
                "lite_id": item_id,
                "lite_name": lite_item,
                "lite_variant_id": "",
                "lite_modifier_group": group_name,
                "icequan_field": "code",
                "icequan_value": item_number,
                "match_method": method,
                "status": "matched",
            }
        )

    sweet_group = "甜度"
    for code, lite_label in SQ001_MAP.items():
        items = machine.get("specItemsBySpecNumber", {}).get("SQ001", [])
        item_name = next((it.get("itemName") or it.get("name") for it in items if it.get("number") == code), code)
        add_row("SQ001", code, item_name, sweet_group, lite_label, "exact_name")

    for code, (group_candidates, lite_label) in SQ002_MAP.items():
        items = machine.get("specItemsBySpecNumber", {}).get("SQ002", [])
        item_name = next((it.get("itemName") or it.get("name") for it in items if it.get("number") == code), code)
        matched_groups = [
            name
            for name in group_candidates
            if name in groups and lite_label in groups[name]["items"]
        ]
        if not matched_groups:
            rows.append(
                {
                    "machine_type": "spec-item",
                    "machine_number": code,
                    "machine_name": item_name,
                    "lite_id": "",
                    "lite_name": lite_label,
                    "lite_variant_id": "",
                    "lite_modifier_group": "/".join(group_candidates),
                    "icequan_field": "code",
                    "icequan_value": code,
                    "match_method": "exact_name",
                    "status": "empty",
                }
            )
            continue
        for group_name in matched_groups:
            add_row("SQ002", code, item_name, group_name, lite_label, "exact_name")

    for code, (group_name, lite_label) in SQ004_MAP.items():
        items = machine.get("specItemsBySpecNumber", {}).get("SQ004", [])
        item_name = next((it.get("itemName") or it.get("name") for it in items if it.get("number") == code), code)
        add_row("SQ004", code, item_name, group_name, lite_label, "spec_master_exception")

    return rows


def build_lite_ready(product_rows: list[dict], modifier_rows: list[dict], groups: dict[str, dict]) -> dict:
    product_mappings: list[dict] = []
    seen_products: set[tuple[str, str, str]] = set()

    recipe_rows = [r for r in product_rows if r["machine_type"] == "recipe" and r["status"] == "matched"]
    for r in recipe_rows:
        if r["icequan_field"] not in ("product_code", "spec_code"):
            continue
        pid = r["lite_id"]
        vid = r.get("lite_variant_id") or ""
        sig = (pid, vid, r["icequan_field"])
        if sig in seen_products:
            continue
        seen_products.add(sig)
        row: dict[str, Any] = {
            "productId": pid,
            "fieldKey": r["icequan_field"],
            "value": r["icequan_value"],
        }
        if vid:
            row["variantId"] = vid
        product_mappings.append(row)

    modifier_mappings: list[dict] = []
    seen_mod: set[tuple[str, str]] = set()
    for r in modifier_rows:
        if r["status"] != "matched" or not r["lite_id"]:
            continue
        group_name = r["lite_modifier_group"]
        g = groups.get(group_name)
        if not g:
            continue
        sig = (g["id"], r["lite_id"])
        if sig in seen_mod:
            continue
        seen_mod.add(sig)
        modifier_mappings.append(
            {
                "modifierGroupId": g["id"],
                "modifierItemId": r["lite_id"],
                "fieldKey": "code",
                "value": r["icequan_value"],
            }
        )

    return {
        "productMappings": product_mappings,
        "modifierMappings": modifier_mappings,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def verify(product_csv: list[dict], plan_rows: list[dict], ready: dict) -> dict:
    matched_products = [r for r in product_csv if r.get("status") == "matched"]
    spec_items = [r for r in plan_rows if r["machine_type"] == "spec-item"]
    product_rows_ready = [r for r in plan_rows if r["machine_type"] == "recipe" and r["status"] == "matched"]
    return {
        "product_csv_matched": len(matched_products),
        "product_mapping_rows": len(product_rows_ready),
        "product_mappings": len(ready["productMappings"]),
        "modifier_plan_rows": len(spec_items),
        "modifier_matched": sum(1 for r in spec_items if r["status"] == "matched"),
        "modifier_empty": sum(1 for r in spec_items if r["status"] == "empty"),
        "sq004_matched": sum(
            1
            for r in spec_items
            if r["machine_number"].startswith("SI001")
            and int(r["machine_number"][2:]) >= 13
            and r["status"] == "matched"
        ),
    }


def default_paths(prefix: str, exports_dir: Path) -> dict[str, Path]:
    return {
        "machine_catalog": exports_dir / f"{prefix}-2d-machine-catalog.json",
        "lite_catalog": exports_dir / f"{prefix}-lite-catalog.json",
        "product_csv": exports_dir / f"{prefix}-product-mapping-status.csv",
        "out_csv": exports_dir / f"{prefix}-icequan-mapping-plan.csv",
        "out_json": exports_dir / f"{prefix}-icequan-lite-ready.json",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build icequan mapping plan and lite-ready JSON.")
    parser.add_argument("--prefix", required=True, help="Store slug for export filenames, e.g. Chamoon")
    parser.add_argument("--exports-dir", type=Path, default=DEFAULT_EXPORTS)
    parser.add_argument("--machine-catalog", type=Path)
    parser.add_argument("--lite-catalog", type=Path)
    parser.add_argument("--product-csv", type=Path)
    parser.add_argument("--out-csv", type=Path)
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args()

    paths = default_paths(args.prefix, args.exports_dir)
    machine_path = args.machine_catalog or paths["machine_catalog"]
    lite_path = args.lite_catalog or paths["lite_catalog"]
    product_path = args.product_csv or paths["product_csv"]
    out_csv = args.out_csv or paths["out_csv"]
    out_json = args.out_json or paths["out_json"]

    machine = load_json(machine_path)
    lite = load_json(lite_path)
    product_csv = load_product_rows(product_path)
    groups = build_group_index(lite["modifierGroups"])

    product_rows = build_product_plan_rows(product_csv)
    modifier_rows = build_modifier_plan_rows(groups, machine)
    all_rows = product_rows + modifier_rows
    ready = build_lite_ready(product_rows, modifier_rows, groups)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    write_csv(out_csv, all_rows)
    out_json.write_text(json.dumps(ready, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = verify(product_csv, all_rows, ready)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
