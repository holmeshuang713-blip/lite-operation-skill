# API Endpoints

## 2d奶茶机后台

| Item | Value |
|------|-------|
| SSO entry | `https://apcplite.2d.ltd/dashboard` (not `/dpcp/library` for token flow) |
| API base | `https://apcplite.2d.ltd/svcApi` |
| OAuth (password) | `POST /oauth/token?username=...&password=...&grant_type=password` with `Authorization: Basic YXBjcDoxMjM0NTY=` |

### Read endpoints

| Endpoint | Purpose |
|----------|---------|
| `POST /dpcp/product/library/page` | Recipe list (`page`, `pageSize`, `search`) |
| `GET /dpcp/spec` | Spec dimensions (SQ001, SQ002, …) |
| `GET /dpcp/specItem/ofspec/{specNumber}` | Spec items for one dimension |
| `GET /dpcp/product/getProductBaseDetail/{id}` | Recipe detail + `productSpecs` |

Script: [fetch-2d-catalog.py](../scripts/fetch-2d-catalog.py)

## Lite

Auth: `POST /v1/auth/login` → Bearer token. See [lite-operation-workflow](../../lite-operation-workflow/SKILL.md).

### Catalog read

| Endpoint | Purpose |
|----------|---------|
| `GET /v1/stores/{storeId}/products` | Products + embedded modifier groups |
| `GET /v1/stores/{storeId}/modifier-groups` | All modifier groups + items |

Script: [fetch-lite-catalog.py](../scripts/fetch-lite-catalog.py)

### icequan plugin

| Endpoint | Method | Body |
|----------|--------|------|
| `/v1/stores/{storeId}/preparation-plugins/icequan/product-mappings` | GET / PUT | JSON array |
| `/v1/stores/{storeId}/preparation-plugins/icequan/modifier-mappings` | GET / PUT | JSON array |
| `/v1/stores/{storeId}/preparation-plugins` | GET | `configSchema` lists `product_code`, `spec_code`, `code` fields |

`PUT` replaces the full mapping list for that endpoint.

### Modifier group maintenance (optional)

Only when the user explicitly asks to change Lite modifier groups:

| Endpoint | Method |
|----------|--------|
| `/v1/stores/{storeId}/modifier-groups` | POST |
| `/v1/stores/{storeId}/modifier-groups/{groupId}` | PATCH |
| `/v1/stores/{storeId}/modifier-groups/{groupId}/items` | POST |
| `/v1/stores/{storeId}/products/{productId}/modifier-groups/{groupId}` | POST |

Temperature group layout is a **menu design decision**, not part of the default icequan mapping workflow.
