# Icequan Mapping Rules

## Direction

**2d奶茶机后台 → Lite** only. Lite drives what gets a mapping row; unmatched Lite targets stay `empty` in the plan CSV.

## Product mappings (`product-mappings`)

Each matched CSV row produces **two** PUT rows:

| fieldKey | Source |
|----------|--------|
| `product_code` | Recipe number, e.g. `P0001` |
| `spec_code` | Cup spec item, e.g. `SI0011` or `SI0012` |

When Lite splits cup sizes into variants, set `variantId` on both rows for that variant.

**SQ003 (Tamaño) never appears in `modifier-mappings`.**

## SQ001 Azúcar → 甜度

| 2d item | Lite item name |
|---------|----------------|
| SI0001 | 100%（默认） |
| SI0002 | 120% |
| SI0003 | 30% |
| SI0004 | 50% |
| SI0005 | 0% |
| SI0006 | 70% |

## SQ002 Temperatura → temperature modifier group(s)

Match by **exact Lite item name** after normalization.

| 2d item | Lite item | Group rule |
|---------|-----------|------------|
| SI0008 Sin hielo | 去冰 | Every Lite group named 温度（冷）, 温度（热）, or legacy 温度（热饮） that contains this item |
| SI0018 Con hielo | 加冰（默认） | Same as SI0008 |
| SI0009 Caliente | 热 | Only 温度（热） or 温度（热饮） |
| SI0010 Templado | 温 | Only 温度（热） or 温度（热饮） |

When both cold and hot groups exist, SI0008 and SI0018 each produce **one modifier-mapping per group** (same `code`, different `modifierItemId`).

Products without any temperature modifier group (e.g. some fruit teas) do not need SQ002 rows on those products; global modifier-mappings still list all groups that exist in the store.

## SQ004 Selección de té → two Lite groups

Always include all five master-data items, even if no recipe uses SQ004 yet.

| 2d item | Lite group | Lite item |
|---------|------------|-----------|
| SI0013 Jazmín | 茶选项（奶茶） | 绿茶 |
| SI0014 Té negro | 茶选项（奶茶） | 红茶 |
| SI0015 Aroma de osmanthus | 茶选项（新中式） | Aroma de osmanthus |
| SI0016 Té Bi Luo Chun… | 茶选项（新中式） | Té Bi Luo Chun de magnolia blanca |
| SI0017 Té Dancong | 茶选项（新中式） | Té Dancong |

## PUT payload shape (Lite API)

```json
{ "productId": "...", "variantId": "...", "fieldKey": "product_code", "value": "P0001" }
```

```json
{ "modifierGroupId": "...", "modifierItemId": "...", "fieldKey": "code", "value": "SI0001" }
```

Do **not** send `{ "fields": { "product_code": "P0001" } }` — Lite stores empty values.

## Out of scope

Do not generate mapping rows for Lite-only dimensions with no 2d spec:
- 爆爆珠 flavor group
- 奶茶口味（仅红茶）
- 小料 (unless 2d adds a matching spec later)
