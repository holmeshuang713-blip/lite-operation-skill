#!/usr/bin/env python3
"""Fetch Lite products and modifier-groups for icequan mapping."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXPORTS = REPO_ROOT / "exports"


def curl_json(method: str, url: str, token: str, body: dict | None = None) -> object:
    cmd = ["curl", "-sS", "-m", "60", "-X", method, url, "-H", f"Authorization: Bearer {token}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def login(base_url: str, email: str, password: str) -> str:
    out = subprocess.check_output(
        [
            "curl",
            "-sS",
            "-m",
            "20",
            "-X",
            "POST",
            f"{base_url}/v1/auth/login",
            "-H",
            "Content-Type: application/json",
            "-d",
            json.dumps({"email": email, "password": password}),
        ],
        text=True,
    )
    data = json.loads(out)
    if "token" not in data:
        raise SystemExit(f"Lite login failed: {data}")
    return data["token"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--store-id", required=True)
    parser.add_argument("--base-url", default="https://lite-es1.palmnet.co")
    parser.add_argument("--email", default="admin@palmnet.co")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--token", help="Skip login when a bearer token is already available")
    parser.add_argument("--exports-dir", type=Path, default=DEFAULT_EXPORTS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    token = args.token or login(args.base_url.rstrip("/"), args.email, args.password)
    base = args.base_url.rstrip("/")
    products = curl_json("GET", f"{base}/v1/stores/{args.store_id}/products", token)
    groups = curl_json("GET", f"{base}/v1/stores/{args.store_id}/modifier-groups", token)

    product_list = products.get("products", []) if isinstance(products, dict) else products
    group_list = groups.get("modifierGroups", []) if isinstance(groups, dict) else groups

    out_path = args.out or (args.exports_dir / f"{args.prefix}-lite-catalog.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "storeId": args.store_id,
        "fetchedAt": date.today().isoformat(),
        "productCount": len(product_list),
        "modifierGroupCount": len(group_list),
        "products": product_list,
        "modifierGroups": group_list,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path), "products": len(product_list), "modifierGroups": len(group_list)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
