# BIZWISE (working name)

> Status: M1 database foundation, M2 identity and business profile, and M3 generic catalog, and M4 generic orders with required idempotency keys, and M5 manual customer/product data entry are implemented and tested, plus the authenticated customer file upload endpoint. The project name may change.

BIZWISE is a modular, API-first business platform for small and medium-sized businesses that have no ERP or reliable way to collect and organize business data.

Its starting point is **data**, not ERP: help a business discover, collect, clean, validate, and use its data before automating operations or adding AI.

## Implemented and tested

- M1 database foundation: PostgreSQL settings, SQLAlchemy, Alembic, database health endpoint.
- M2 identity and business profile: email/password + JWT, Argon2id, optional Google login (disabled until configured), businesses and memberships with roles.
- M3 generic catalog: business domains, categories, products, typed attributes, variants, option groups/options, server-side price quote, public catalog with pagination.
- M4 generic orders: guest/account ordering, snapshots, generic statuses, required UUID idempotency key with replay/conflict handling.
- Customer file upload endpoint: authenticated owner/admin upload with streaming size limit. It stores the original file only; it does not parse rows yet.

## Not implemented yet

Payments, billing, inventory, customer import parsing/mapping/review, manual customer creation, password reset, email verification, refresh tokens, membership invitations, frontend, deployment, and live PostgreSQL verification on the build machine.

## Start here

1. [AGENTS.md](AGENTS.md) — rules for developers and AI agents.
2. [Project vision](docs/PROJECT_VISION.md)
3. [Current state](docs/handover/CURRENT_STATE.md)
4. [Next agent guide](docs/handover/NEXT_AGENT.md)
5. [Decision register](docs/decisions/README.md)
6. [Roadmap](docs/ROADMAP.md)

## Important status rule

Accepted decisions, proposals, implemented features, and tested features are different states. This documentation labels them explicitly. A roadmap item is not implemented functionality.
