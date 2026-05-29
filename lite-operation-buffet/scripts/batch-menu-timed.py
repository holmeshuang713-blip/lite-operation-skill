#!/usr/bin/env python3
"""Batch-set menu item countsTowardRound (计时) via Lite store API.

See lite-operation-buffet/SKILL.md. Prefer curl-based batch on hosts with Python SSL issues.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

EXCLUDED_CATEGORY_PATTERNS = re.compile(
    r"buffet|postre|caf[eé]|bebida|cerveza|vino|infusion",
    re.IGNORECASE,
)


def api(method: str, url: str, token: str, body: dict | None = None) -> tuple[int, dict | str]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode()
            if not raw:
                return resp.status, {}
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return e.code, payload


def login(base: str, email: str, password: str) -> str:
    status, data = api(
        "POST",
        f"{base}/v1/auth/login",
        "",
        {"email": email, "password": password},
    )
    if status != 200 or not isinstance(data, dict) or "token" not in data:
        raise RuntimeError(f"login failed: {status} {data}")
    return data["token"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="https://lite-es1.palmnet.co")
    parser.add_argument("--email", default="admin@palmnet.co")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--store-id", required=True)
    parser.add_argument("--menu-id", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    token = login(args.base, args.email, args.password)
    store = args.store_id
    menu = args.menu_id

    _, products_data = api("GET", f"{args.base}/v1/stores/{store}/products", token)
    products = products_data.get("products", [])
    product_by_id = {p["id"]: p for p in products}

    _, cats_data = api("GET", f"{args.base}/v1/stores/{store}/categories", token)
    categories = {c["id"]: (c.get("name") or {}).get("_base", "") for c in cats_data.get("categories", [])}

    def product_excluded(pid: str) -> tuple[bool, str]:
        p = product_by_id.get(pid)
        if not p:
            return True, "unknown product"
        name = (p.get("name") or {}).get("_base", "")
        if re.search(r"buffet", name, re.I):
            return True, f"product name {name}"
        for link in p.get("categoryLinks") or []:
            cid = link.get("categoryId")
            cname = categories.get(cid, "")
            if EXCLUDED_CATEGORY_PATTERNS.search(cname):
                return True, f"category {cname}"
        return False, ""

    _, items_data = api("GET", f"{args.base}/v1/stores/{store}/menus/{menu}/items", token)
    items = items_data.get("items", [])

    enable: list[dict] = []
    disable: list[dict] = []
    for it in items:
        if it.get("itemType") != "product":
            continue
        pid = it["itemId"]
        excluded, reason = product_excluded(pid)
        row = {
            "productId": pid,
            "name": (it.get("productName") or {}).get("_base", ""),
            "menuItemId": it.get("id") or "",
            "reason": reason,
        }
        if excluded:
            disable.append(row)
        else:
            enable.append(row)

    print(f"menu items: {len(items)}")
    print(f"enable timed: {len(enable)}")
    print(f"skip timed: {len(disable)}")

    if args.dry_run:
        for row in enable[:5]:
            print("  enable sample:", row["name"], row["productId"][:8])
        for row in disable[:5]:
            print("  skip sample:", row["name"], row["reason"])
        return 0

    ensured = 0
    for row in enable + disable:
        if row["menuItemId"]:
            continue
        pid = row["productId"]
        status, _ = api(
            "PATCH",
            f"{args.base}/v1/stores/{store}/menus/{menu}/items/{pid}/availability",
            token,
            {"isActive": True},
        )
        if status not in (200, 204):
            print(f"availability failed {row['name']}: {status}", file=sys.stderr)
            continue
        ensured += 1

    _, items_data = api("GET", f"{args.base}/v1/stores/{store}/menus/{menu}/items", token)
    id_by_product = {it["itemId"]: it.get("id") for it in items_data.get("items", [])}

    updated_on = updated_off = failed = 0
    for row in enable:
        mid = id_by_product.get(row["productId"]) or ""
        if not mid:
            failed += 1
            print(f"no menuItemId: {row['name']}", file=sys.stderr)
            continue
        status, body = api(
            "PATCH",
            f"{args.base}/v1/stores/{store}/menu-items/{mid}/limits",
            token,
            {"countsTowardRound": True},
        )
        if status in (200, 204):
            updated_on += 1
        else:
            failed += 1
            print(f"limits on failed {row['name']}: {status} {body}", file=sys.stderr)

    for row in disable:
        mid = id_by_product.get(row["productId"]) or ""
        if not mid:
            continue
        status, _ = api(
            "PATCH",
            f"{args.base}/v1/stores/{store}/menu-items/{mid}/limits",
            token,
            {"countsTowardRound": False},
        )
        if status in (200, 204):
            updated_off += 1

    print(f"ensured menuItem rows: {ensured}")
    print(f"timed ON: {updated_on}, timed OFF: {updated_off}, failed: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
