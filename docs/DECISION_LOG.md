# Decision Log

Chronological summary. The ADR is the authoritative record for each decision.

| Date | Decision | Status | ADR |
|---|---|---|---|
| 2026-12-18 | Greenfield, isolated project with a later real-workflow pilot | Accepted | [ADR-0001](decisions/ADR-0001-greenfield-isolated-project.md) |
| 2026-12-18 | Data-first product direction and Data Foundation | Accepted | [ADR-0002](decisions/ADR-0002-data-foundation.md) |
| 2026-12-18 | Modular monolith initially | Proposed | [ADR-0003](decisions/ADR-0003-modular-monolith.md) |
| 2026-12-18 | Customers-only first vertical slice | Accepted | [ADR-0004](decisions/ADR-0004-customers-only-first-slice.md) |
| 2026-12-18 | One user, many businesses, role per membership | Accepted | [ADR-0005](decisions/ADR-0005-membership-model.md) |
| 2026-12-18 | Tenant-isolation strategy | Proposed | [ADR-0006](decisions/ADR-0006-tenant-isolation.md) |
| 2026-12-18 | Hybrid industry templates with customization | Proposed | [ADR-0007](decisions/ADR-0007-industry-templates.md) |
| 2026-12-18 | Initial technology stack | Proposed | [ADR-0008](decisions/ADR-0008-technology-stack.md) |
| 2026-12-18 | Documentation, ADR, and handover system | Accepted | [ADR-0009](decisions/ADR-0009-documentation-handover-system.md) |

## 2026-12-18 — Preview plus review staging

After a customer file is preserved, BIZWISE will preview it and read rows into a review staging area. No row becomes an official customer before human approval.

## 2026-12-18 — Column mapping

The system may suggest column mappings from headers and value patterns, but a human must confirm or correct them before processing. Confirmed mappings may be reused for future files.

## 2026-12-18 — Simple start: manual user input

Mohamed simplified the immediate start: begin with one data-acquisition path, direct user input, before expanding to more sources.

## 2026-12-18 — Product foundation baseline

BIZWISE is two-sided. First prototype is one restaurant with owner and customer paths. Manual user input is the first data-acquisition implementation. Modular monolith, FastAPI, PostgreSQL, business ID tenant boundary, application authorization plus Row-Level Security are the current baseline.

- 18 Dec 2026: M2 identity/business profile implemented locally — email+password+JWT, Argon2id, optional Google ID-token login (disabled until GOOGLE_CLIENT_ID), User/Business/Membership with per-business roles, ResponseSignal everywhere. See ADR-0011. Not committed/pushed.
- 18 Dec 2026: M3 generic catalog core approved and implemented locally — categories, products, typed attributes, variants, option groups/options, server-side pricing, public catalog read. Restaurants validate first; no restaurant concepts in core. See ADR-0012. Not committed/pushed.
- 18 Dec 2026: M4 orders — guest + account ordering, generic statuses, required UUID idempotency key scoped by business with payload hash, stored response replay, 409 on payload mismatch, atomic commit. See ADR-0013. Implemented locally on fix/security-basics; not committed/pushed.
- 19 Dec 2026: M5 manual data — customer name+phone required with optional extras, duplicate-phone warning with human confirmation, phone normalization with original preserved, customers create/list/search/update, products owner list/search/update, no delete yet. ADR-0014. Implemented locally on feature/m5-manual-data; not committed/pushed.
