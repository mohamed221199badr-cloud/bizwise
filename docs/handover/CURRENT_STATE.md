# Current State

Last verified: 2026-12-18

## Status

Documentation and architecture discovery. No application implementation has started.

## Current milestone

Design the Data Foundation customers-only first slice.

## Implemented and tested

- Implemented application features: none.
- Tested application features: none.
- Documentation set: created locally as an isolated documentation workspace.
- Tenant-isolation decision chapter: 10-page book-style PDF with editable HTML source in `docs/book/`; ADR-0006 remains Proposed.

## Approved decisions

- Greenfield, isolated project; later real-workflow pilot in its own isolated setup.
- Data-first direction with Data Onboarding and Operational Data Capture.
- Customers-only first vertical slice.
- One user may belong to many businesses, with a separate role per business.
- Documentation, ADR, and handover system.

## Proposed, not approved

- Modular monolith as the initial deployment shape.
- Tenant isolation through shared schema, application checks, and Row-Level Security.
- Hybrid industry templates with customization.
- Initial technology stack.
- Detailed module boundaries and API contracts.

## Repository state

No BIZWISE GitHub repository, local Git repository, branch, or commit was found or verified when this documentation was created. These files were prepared locally only. Nothing was committed, pushed, merged, published, or deployed.

## Known gaps and blockers

- Tenant-isolation decision is deferred by Mohamed; ADR-0006 remains Proposed.
- Customer core/custom field boundary is pending.
- Authentication and first-slice roles are pending.
- Duplicate identity and merge rules are pending.
- Source-file storage and retention rules are pending.
- Final stack and repository setup are pending.
- Project name is a working name and may change.

## Next recommended action

Follow the mini-RAG-style sequence for the customer-file feature: architecture, controller logic, then API route. Return to tenant isolation later.

## Learning/build sequence update — 18 Dec 2026

Mohamed chose to follow the mini-RAG beginning sequence and terminology: architecture first, then controllers containing logic, then an API route per feature, with database work later as in the course. Start from Episode 7 file-upload concepts and apply them gradually to the BIZWISE customer-file feature. This transfers method and terminology only; BIZWISE isolation still applies and no mini-RAG code/data is imported.

## Implementation through Episode 7 — 18 Dec 2026

Implemented locally in `src/`: FastAPI app, base route, customer-import upload route, Base/Business/CustomerImport controllers, settings, ResponseSignal, chunked file writing, safe unique filenames, and business-folder storage. Tests: 4 passed, 1 warning. No database/auth/tenant-isolation implementation yet. Summary PDF: `docs/book/episodes-01-07-summary.pdf` (6 pages).

Decision: customer-file flow is preview plus review staging; direct customer creation from an uploaded file is rejected.

M1 implemented locally 2026-12-18: PostgreSQL DATABASE_URL setting, SQLAlchemy Base/engine/session, Alembic setup, database health endpoint, Docker Compose PostgreSQL service, tests. Live PostgreSQL connection not verified on this machine because Docker/PostgreSQL are unavailable; health path verified with SQLite test override. Full suite: 6 passed, 1 warning.


## M1 update — 18 December 2026

M1 database foundation implemented: PostgreSQL `DATABASE_URL`, SQLAlchemy Base/engine/session, Alembic setup, `/api/v1/health/database`, Docker Compose PostgreSQL, illustrated Chapter 1 book PDF. Full tests: 6 passed, 1 warning. Live PostgreSQL not verified on build machine; health/session path verified with SQLite test override. Next decision: M2 identity/business profile.


## M2 update — 18 December 2026

M2 implemented locally: auth register/login/me, optional Google login, businesses create/list/get/update with membership+role checks, Alembic migration 9a1187fa12ee. Tests: 10 passed, 1 warning. ResponseSignal method applied project-wide. Not committed/pushed; live PostgreSQL still unverified.


## M3 update — 18 December 2026

Generic catalog implemented locally: business domains, categories, products, attributes, variants, option groups/options, price quote service, public catalog. Migration d8a7b38bb80e. Tests: 12 passed, 1 warning. Not committed/pushed.


## Security basics update — 18 December 2026

Implemented and tested on branch fix/security-basics: M1 database foundation, M2 identity and business profile, M3 generic catalog, and the customer file upload endpoint. Upload now requires an authenticated owner/admin member and enforces size while streaming. Auth dependency raises HTTP 401 with the same signal body. JWT_SECRET_KEY has no default and startup fails without a real secret. Auth endpoints are rate limited in-process. Registration race returns 409. Public catalog payloads are bulk-loaded and paginated in SQL.

Still not implemented: orders, payments, billing, inventory, customer import parsing/mapping/review, manual customer creation, password reset, email verification, refresh tokens, membership invitations, frontend, deployment, and live PostgreSQL verification on the build machine. ADR statuses were not changed by this update.


## M4 update — 18 December 2026

Generic orders implemented locally: guest/account ordering, snapshots, server totals, generic status transitions, required idempotency key with unique (business_id, idempotency_key), payload hash, stored response replay, 409 conflict, atomic commit. Migration c0368576996e. ADR-0013. Not committed/pushed/deployed. Live PostgreSQL concurrency unverified.


## M5 update — 19 December 2026

Manual customers and product management implemented locally on feature/m5-manual-data. Migration 60b0eaaa4f38. Tests 30 passed, 1 warning. Not committed/pushed/deployed. Open decisions: RLS, audit trail, soft deletes.

Logging added 19 Dec 2026: central logger, response middleware, exception-handler and try/except boundary logs, no secrets/PII. Tests 31 passed, 1 warning.

## Audit event log and soft delete (20 Dec 2026)
Event log beside current tables, ORM-listener capture, soft delete with restore for customers/products, owner/admin activity timeline, events kept forever. ADR-0015.
