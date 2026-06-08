---
name: lite-icequan-match
description: Build and optionally write icequan (冰全奶茶机) plugin mappings from 2d奶茶机后台 recipe/spec data to Lite products and modifier items. Use when the user wants 2d machine to Lite mapping, icequan product-mappings, modifier-mappings, recipe Pxxxx to product, SQ001/SQ002/SQ004 spec-item codes, or Chamoon-style tea machine integration.
---

# Lite Icequan Match

Use this skill for **one-way mapping**: **2d奶茶机后台 → Lite `icequan` plugin**.

Shared operating rules live in [lite-operation-workflow](../lite-operation-workflow/SKILL.md).

Always apply the shared rules first, especially:
- confirm environment, store, and exact change before any write
- verify token, store scope, and current admin context
- do not reuse IDs from another environment or another store

When talking to the user, call the upstream system **2d奶茶机后台**, not DPCP.

API path segments may still contain `/dpcp/...`; that is an implementation detail.

Mapping rules detail: [references/mapping-rules.md](references/mapping-rules.md)

API endpoints: [references/api-endpoints.md](references/api-endpoints.md)

## Hard Safety Gate

Before any Lite write (`PUT` icequan mappings or Lite catalog edits), explicitly confirm:
- target Lite environment
- target store
- exact change
- action type: `inspect-only` (default) or `write`

Do not `PUT` icequan mappings unless the user explicitly asks to write back.

## Required Input

| Input | Notes |
|-------|-------|
| `--prefix` | Store slug for local exports, e.g. `Chamoon` |
| Lite `storeId` | Target store |
| Lite base URL | e.g. `https://lite-es1.palmnet.co` |
| 2d username / password | Recipe library account |
| `{prefix}-product-mapping-status.csv` | Human-reviewed recipe → Lite product rows (`status=matched`) |

Optional:
- existing bearer tokens for Lite or 2d API
- `--exports-dir` (default: repo `exports/`, gitignored)

## Workflow

### 1. Pull 2d奶茶机后台 catalog

```bash
python3 lite-icequan-match/scripts/fetch-2d-catalog.py \
  --prefix Chamoon \
  --username Chamoon_HQ \
  --password '***'
```

Output: `exports/{prefix}-2d-machine-catalog.json`

### 2. Pull Lite catalog

```bash
python3 lite-icequan-match/scripts/fetch-lite-catalog.py \
  --prefix Chamoon \
  --store-id <store-uuid>
```

Output: `exports/{prefix}-lite-catalog.json`

### 3. Maintain product mapping CSV

Create or update `exports/{prefix}-product-mapping-status.csv`.

Each matched row links one recipe + cup size to one Lite product (and variant when applicable).

Required columns (minimum):
- `machine_number`, `machine_name`, `spec_code`, `spec_label`
- `lite_product_id`, `lite_product_name`, `lite_variant_id`, `lite_variant_name`
- `icequan_product_code`, `icequan_spec_code`
- `status` (`matched` / `empty` / `ambiguous`)

Unresolved recipe ↔ product pairs stay non-`matched`; do not guess.

### 4. Generate mapping plan

```bash
python3 lite-icequan-match/scripts/build-icequan-mapping.py --prefix Chamoon
```

Outputs:
- `exports/{prefix}-icequan-mapping-plan.csv` — audit table
- `exports/{prefix}-icequan-lite-ready.json` — payloads for `PUT`

Inspect summary JSON stdout:
- `modifier_empty` must be `0` before write
- `product_mappings` count = 2 × matched CSV rows (one `product_code`, one `spec_code` per row)

### 5. Write back (only when user confirms)

**Critical:** Lite API expects `fieldKey` + `value` per row, **not** a nested `fields` object.

```bash
# product-mappings: array of { productId, variantId?, fieldKey, value }
curl -X PUT "$BASE/v1/stores/$STORE/preparation-plugins/icequan/product-mappings" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data-binary @"exports/{prefix}-icequan-lite-ready-product.json"

# modifier-mappings: array of { modifierGroupId, modifierItemId, fieldKey: "code", value }
curl -X PUT "$BASE/v1/stores/$STORE/preparation-plugins/icequan/modifier-mappings" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data-binary @"exports/{prefix}-icequan-lite-ready-modifier.json"
```

Split `lite-ready.json` into two arrays before `PUT`, or pipe with `jq`.

After `PUT`, `GET` the same endpoints and confirm every row has non-empty `value`.

## Mapping Summary

| 2d dimension | icequan target | Field |
|--------------|----------------|-------|
| Recipe Pxxxx | Lite product (+ variant) | `product-mappings` → `product_code` |
| Cup SQ003 (SI0011/SI0012) | Same product row | `product-mappings` → `spec_code` |
| Sweetness SQ001 | Lite「甜度」items | `modifier-mappings` → `code` |
| Temperature SQ002 | Lite temperature group(s) | `modifier-mappings` → `code` |
| Tea SQ004 |「茶选项（奶茶）」+「茶选项（新中式）」| `modifier-mappings` → `code` |

SQ003 never goes into `modifier-mappings`.

See [mapping-rules.md](references/mapping-rules.md) for SQ002 cold/hot group pairing and SQ004 split.

## Verification Checklist

- Every recipe in CSV has `status=matched` with valid Lite IDs
- `product-mappings`: each variant has `product_code` and `spec_code` rows
- SQ001: 6 sweetness items matched
- SQ002: SI0008/SI0018 mapped to each Lite group that contains 去冰 / 加冰（默认）; SI0009/SI0010 only on hot-temperature group names
- SQ004: 5 tea items on correct groups
- Plan CSV has zero `empty` rows
- After write: `GET` returns non-empty `value` for all rows

## Deliverables

All generated files go under local `exports/` (not committed).

| File | Purpose |
|------|---------|
| `{prefix}-2d-machine-catalog.json` | 2d recipe + spec snapshot |
| `{prefix}-lite-catalog.json` | Lite products + modifier groups |
| `{prefix}-product-mapping-status.csv` | Human-approved product links |
| `{prefix}-icequan-mapping-plan.csv` | Full audit table |
| `{prefix}-icequan-lite-ready.json` | PUT-ready payloads |

## Response Style

Report only:
- prefix and store
- inspect vs write
- matched / empty counts
- verification results
- any row still needing human decision

Do not report hidden assumptions as facts.
