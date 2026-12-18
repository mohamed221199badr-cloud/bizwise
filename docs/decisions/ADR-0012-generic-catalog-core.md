# ADR-0012: Generic Catalog Core with Domain Extensions

Status: Accepted by Mohamed and implemented locally (18 December 2026). Not committed or pushed yet. Migration d8a7b38bb80e. Tests: 12 passed, 1 warning.

## Context
M3 was first framed as restaurant menu. Mohamed clarified BIZWISE is a general multi-tenant platform; code must be reusable, maintainable, scalable, and general for any business. Restaurants validate first without hardcoding restaurant concepts into the shared core.

## Decision
Build a Generic Catalog & Product Management module: categories, products, typed attributes, variants, option groups, options, integer-minor-unit pricing. Industry specifics go in domain extension tables only when a real need appears. Full model and examples: docs/architecture/M3_GENERIC_CATALOG_PROPOSAL.md.

## Alternatives
- One JSONB generic table: weak validation and querying. Rejected for core facts.
- Separate per-industry tables: duplicated logic. Rejected.
- Full EAV: poor integrity/maintainability. Rejected.
