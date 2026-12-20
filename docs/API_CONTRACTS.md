# API Contracts

> Status: proposed conventions only. No API has been implemented, and no endpoint below is a finalized contract.

## Principles

- API-first: web, Android, Telegram, integrations, and AI tools consume backend capabilities through documented APIs.
- Business rules and authorization stay on the backend.
- Versioned REST APIs with OpenAPI documentation are proposed.
- Consistent success and error formats.
- Pagination and filtering for list endpoints.
- Input validation on the server.
- Idempotency for sensitive write operations where appropriate.
- A clear deprecation policy before external clients depend on an API.

## Authorization rule

Every business-scoped request must verify:

1. The authenticated user identity.
2. The user's membership in the active business.
3. The role and permission for the requested action.

A client-supplied business ID is never sufficient by itself.

## First-slice API needs

The customers-only slice will need capabilities for:

- Business profile creation and retrieval.
- Customer file upload.
- Import preview and column mapping.
- Validation and duplicate-candidate review.
- Import approval or rejection.
- Manual customer creation.
- Customer list, search, and retrieval.
- Import history retrieval.

Exact paths, schemas, status codes, and error codes require design approval and must be documented here when finalized.

## Module APIs

Internal module contracts should be explicit application-service interfaces. External module route groups must follow platform-wide authentication, tenant-context, error, pagination, and authorization rules.

## Orders API (M4, implemented locally)

- `POST /api/v1/businesses/{business_id}/orders` — guest or authenticated customer. Header `Idempotency-Key: <uuid>` is required. Body: customer_name, customer_phone, items[{product_id, variant_id?, option_ids[], quantity}]. Server validates catalog selections, calculates totals, snapshots names/prices. Same key + same payload replays the original 201 response; same key + different payload returns 409 `idempotency_key_conflict`; missing/invalid key returns 400 `idempotency_key_required`.
- `GET /api/v1/businesses/{business_id}/orders?limit=&offset=` — business members only.
- `GET /api/v1/businesses/{business_id}/orders/{order_id}` — business members only.
- `PATCH /api/v1/businesses/{business_id}/orders/{order_id}/status` — owner/admin only; generic statuses with guarded transitions.

## Manual data API (M5, implemented locally)

- `POST /api/v1/businesses/{business_id}/customers` — owner/admin. Name+phone required; email/address/notes optional. Duplicate normalized phone returns 409 `customer_duplicate_warning` with existing customers unless `confirm_duplicate: true`.
- `GET /api/v1/businesses/{business_id}/customers?q=&limit=&offset=` — members; search by name or phone.
- `PATCH /api/v1/businesses/{business_id}/customers/{customer_id}` — owner/admin.
- `GET /api/v1/businesses/{business_id}/products?q=&limit=&offset=` — members; includes inactive products.
- `PATCH /api/v1/businesses/{business_id}/products/{product_id}` — owner/admin; name, description, base_price_cents, is_active.
