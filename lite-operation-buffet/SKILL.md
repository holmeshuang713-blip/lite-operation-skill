---
name: lite-operation-buffet
description: Configure Lite / Palmnet buffet (自助餐) menus—round rules, per-item timing (计时 countsTowardRound), per-person limits, and bulk enable/disable by category. Use when the user mentions buffet rules, 自助餐, 计时, round limit, round interval, time limit, countsTowardRound, or batch timed setup on `https://lite-es1.palmnet.co/admin/menus` (or the same screen in another Lite environment).
---

# Lite Operation Buffet

Use this skill for store-level **buffet menu** work in Lite: menu subscription, buffet rules, and per-line **计时 / 限量** on the menus admin table.

Shared operating rules live in [lite-operation-workflow](../lite-operation-workflow/SKILL.md).

Always apply the shared rules first, especially:

- confirm environment, store, and exact change before any submission
- verify token, store scope, and current admin context
- do not reuse IDs from another environment or another store

API field mapping and paths: [references/menu-api.md](references/menu-api.md).

Prefer API writes over manual page entry. **Do not recreate a menu** when the user only asks to configure buffet or timing on an existing menu.

## Hard Safety Gate

Before any write, explicitly confirm:

- target environment
- target store
- target menu (name or menu ID)
- exact change (buffet rule values, which categories/products get 计时, etc.)

## When To Use This Skill

| User intent | Action |
|-------------|--------|
| Set round limit / interval / meal time limit | `PUT .../menus/{menuId}/buffet-rule` |
| Bulk check 计时 on menu lines | `PATCH .../menu-items/{menuItemId}/limits` with `countsTowardRound` |
| Set 限量 (per person) | same limits endpoint with `maxPerPerson` |
| Add buffet-priced products to menu | `POST .../menus/{menuId}/items` (product creation → `lite-product-batch-management`) |
| Inspect only | `GET` menus, items, buffet-rule |

## Core Concepts

### Buffet rule (menu level)

Stored on the menu. Typical fields:

- `roundLimit` — max dishes per round (integer)
- `roundInterval` — string such as `"8 minutes"`
- `timeLimit` — total meal minutes or `null`

Endpoints: `GET` / `PUT` / `DELETE` `.../menus/{menuId}/buffet-rule`.

### 计时 (per menu line)

Admin column **计时** = API field **`countsTowardRound`** (boolean).

- `true` — dish counts toward buffet round limits
- `false` — excluded from round counting (drinks, desserts, BUFFET SKUs, etc.)

Endpoint: `PATCH /v1/stores/{storeId}/menu-items/{menuItemId}/limits`

Body examples:

```json
{ "countsTowardRound": true }
```

```json
{ "maxPerPerson": 2 }
```

```json
{ "maxPerPerson": null }
```

### menuItemId bootstrap

`GET .../menus/{menuId}/items` may return `"id": ""` until the row exists in the menu-items table.

Before patching limits, for any line missing `id`:

1. `PATCH .../menus/{menuId}/items/{productId}/availability` with `{"isActive": true}`
2. Re-`GET` items and read `id` (menuItemId)

Run availability **sequentially** or with low concurrency; parallel bursts often hit rate limits.

### Default exclusions for bulk 计时 ON

Unless the user gives a different list, **do not** enable 计时 for:

- Products whose name matches `buffet` (case-insensitive)
- Products in categories matching: `buffet`, `postre`, `cafe`, `café`, `bebida`, `cerveza`, `vino`, `infusion`

Enable 计时 for all other products on the target menu.

Always set excluded lines to `countsTowardRound: false` when doing a full-menu pass.

## Preferred Workflow: Bulk 计时

1. Confirm environment, store, menu.
2. Login; resolve `storeId` and `menuId` from `GET /v1/stores` and `GET /v1/stores/{storeId}/menus`.
3. `GET` products + categories; build enable/skip lists.
4. `GET .../menus/{menuId}/items`.
5. For each line missing `id`, `PATCH` availability (sequential).
6. `GET` items again; map `itemId` → `id`.
7. `PATCH` limits: enable → `countsTowardRound: true`; skip → `false`.
8. Verify: count `countsTowardRound` true/false; sample BUFFET + one food line.

Bundled script (use `curl` if Python SSL fails locally):

```bash
python3 lite-operation-buffet/scripts/batch-menu-timed.py \
  --store-id <STORE_ID> \
  --menu-id <MENU_ID> \
  [--base https://lite-es1.palmnet.co] \
  [--dry-run]
```

## Preferred Workflow: Buffet Rule

1. `GET .../menus/{menuId}/buffet-rule` (404 → no rule yet).
2. Confirm `roundLimit`, `roundInterval`, `timeLimit` with user.
3. `PUT .../buffet-rule` with full body.
4. `GET` menus list and confirm `buffetRule` on the menu summary.

## Rate Limits

- Single-product `POST /products` may return `429` with hint to use bulk.
- Use `POST /v1/stores/{storeId}/products/bulk` with `{"products":[...]}` for many new SKUs (product creation is covered by `lite-product-batch-management`).

## Verification

| Check | Pass criteria |
|-------|----------------|
| Buffet rule | `GET buffet-rule` matches requested values |
| 计时 | Excluded names/categories `false`; food lines `true` |
| Menu membership | New drinks/desserts appear in `GET .../items` if user asked to add products |

Report: menu name, counts updated ON/OFF, buffet rule values, and any failed lines.

## Related Skills

- [lite-product-batch-management](../lite-product-batch-management/SKILL.md) — create categories/products (e.g. CERVEZA, BEBIDA, POSTRE) before menu lines exist
- [lite-operation-workflow](../lite-operation-workflow/SKILL.md) — shared auth, environments, safety gates
