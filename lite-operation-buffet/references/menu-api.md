# Lite Menu / Buffet API

Source: production admin bundles (`73433383067f20e0.js`, `7a635bbf5524eb8c.js`) and `https://lite-es1.palmnet.co` verification.

Base: `https://lite-es1.palmnet.co` (prod) / `https://lite-dev.palmnet.co` (dev)

Auth: `Authorization: Bearer <token>`

## Admin columns → API

| Column | Method | Path | Body |
|--------|--------|------|------|
| 可见 | PATCH | `.../menus/{menuId}/items/{productId}/visibility` | `{"isVisible": true\|false}` |
| 税率 | PATCH | `.../menu-items/{menuItemId}/tax-rate` | `{"taxRateId": "<uuid>"}` |
| 覆盖 | PATCH | `.../menu-items/{menuItemId}/variants/{variantId}/price` | `{"priceCents": <int>}` |
| 限量 | PATCH | `.../menu-items/{menuItemId}/limits` | `{"maxPerPerson": <int\|null>}` |
| 计时 | PATCH | `.../menu-items/{menuItemId}/limits` | `{"countsTowardRound": true\|false}` |

- **可见** uses `productId` (`itemId` on the item row).
- **税率 / 覆盖 / 限量 / 计时** use `menuItemId` (`id` on the item row).
- Empty `id`: `PATCH .../items/{productId}/availability` with `{"isActive":true}`, then re-read items.

## Menus

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/stores/{storeId}/menus` | Includes `subscribed`, `itemCount`, `buffetRule` summary |
| POST | `/v1/stores/{storeId}/menus` | Create (skip if menu exists) |
| PATCH | `/v1/stores/{storeId}/menus/{menuId}` | Rename |
| DELETE | `/v1/stores/{storeId}/menus/{menuId}` | Delete |
| PUT | `/v1/stores/{storeId}/menus-order` | `{"menuIds":["..."]}` |
| POST | `/v1/stores/{storeId}/menus/{menuId}/subscribe` | `body: {}` |
| DELETE | `/v1/stores/{storeId}/menus/{menuId}/subscribe` | Unsubscribe |

## Menu items

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/stores/{storeId}/menus/{menuId}/items` | `itemId`, `id`, `countsTowardRound`, … |
| POST | `/v1/stores/{storeId}/menus/{menuId}/items` | `{"itemType":"product","itemId":"<uuid>"}` |
| PATCH | `.../items/{productId}/availability` | Materializes `menuItemId` |
| PATCH | `.../items/{productId}/visibility` | Visibility |

## Buffet rule

| Method | Path | Body |
|--------|------|------|
| GET | `.../menus/{menuId}/buffet-rule` | — |
| PUT | `.../menus/{menuId}/buffet-rule` | See below |
| DELETE | `.../menus/{menuId}/buffet-rule` | — |

```json
{
  "roundLimit": 4,
  "roundInterval": "8 minutes",
  "timeLimit": null
}
```

## Pricing (optional)

| Method | Path |
|--------|------|
| GET | `.../menus/{menuId}/pricing` |
| PATCH | `.../menu-items/{menuItemId}/variants/{variantId}/price` |
| PATCH | `.../menu-items/{menuItemId}/tax-rate` |
