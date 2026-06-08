#!/usr/bin/env python3
"""Fetch 2d奶茶机后台 recipe library, specs, and recipe details."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXPORTS = REPO_ROOT / "exports"
API_BASE = "https://apcplite.2d.ltd/svcApi"
OAUTH_BASIC = "YXBjcDoxMjM0NTY="  # apcp:123456


def curl_json(
    method: str,
    url: str,
    token: str | None = None,
    body: dict | None = None,
    *,
    basic: bool = False,
) -> object:
    cmd = ["curl", "-sS", "-m", "60", "-X", method, url]
    if basic:
        cmd += ["-H", f"Authorization: Basic {OAUTH_BASIC}"]
    elif token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def login_password(username: str, password: str) -> str:
    url = f"{API_BASE}/oauth/token?username={username}&password={password}&grant_type=password"
    data = curl_json("POST", url, basic=True)
    if "access_token" not in data:
        raise SystemExit(f"2d machine login failed: {data}")
    return data["access_token"]


def fetch_library_page(token: str, page: int = 1, page_size: int = 200) -> list[dict]:
    data = curl_json(
        "POST",
        f"{API_BASE}/dpcp/product/library/page",
        token,
        {"page": page, "pageSize": page_size, "search": {}},
    )
    records = data.get("data", {}).get("records") or data.get("records") or []
    return records


def fetch_specs(token: str) -> list[dict]:
    data = curl_json("GET", f"{API_BASE}/dpcp/spec", token)
    if isinstance(data, list):
        return data
    return data.get("data") or data.get("records") or []


def fetch_spec_items(token: str, spec_number: str) -> list[dict]:
    data = curl_json("GET", f"{API_BASE}/dpcp/specItem/ofspec/{spec_number}", token)
    if isinstance(data, list):
        return data
    return data.get("data") or data.get("records") or []


def fetch_recipe_detail(token: str, recipe_id: str) -> dict:
    data = curl_json("GET", f"{API_BASE}/dpcp/product/getProductBaseDetail/{recipe_id}", token)
    if isinstance(data, dict) and "data" in data:
        return data["data"]
    return data if isinstance(data, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--token", help="Skip login when a bearer token is already available")
    parser.add_argument("--exports-dir", type=Path, default=DEFAULT_EXPORTS)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--sleep", type=float, default=0.15, help="Delay between recipe detail requests")
    args = parser.parse_args()

    token = args.token or login_password(args.username, args.password)
    recipes = fetch_library_page(token)
    specs = fetch_specs(token)

    spec_items_by_number: dict[str, list] = {}
    for spec in specs:
        number = spec.get("number")
        if not number:
            continue
        items = spec.get("specItems")
        if not items:
            items = fetch_spec_items(token, number)
        spec_items_by_number[number] = items

    recipe_details: dict[str, dict] = {}
    used_specs: set[str] = set()
    for recipe in recipes:
        rid = recipe.get("id")
        if not rid:
            continue
        detail = fetch_recipe_detail(token, rid)
        recipe_details[rid] = detail
        for ps in detail.get("productSpecs") or []:
            sn = ps.get("specNumber") or ps.get("number")
            if sn:
                used_specs.add(sn)
        time.sleep(args.sleep)

    out_path = args.out or (args.exports_dir / f"{args.prefix}-2d-machine-catalog.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "entry": "https://apcplite.2d.ltd/dashboard",
        "fetchedAt": date.today().isoformat(),
        "recipeCount": len(recipes),
        "recipes": recipes,
        "specs": specs,
        "specItemsBySpecNumber": spec_items_by_number,
        "recipeDetails": recipe_details,
        "specNumbersUsedInRecipes": sorted(used_specs),
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(out_path),
                "recipes": len(recipes),
                "specs": len(specs),
                "specNumbersUsedInRecipes": sorted(used_specs),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
