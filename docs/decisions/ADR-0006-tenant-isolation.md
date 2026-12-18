# ADR-0006: Tenant-Isolation Strategy

- Date: 2026-12-18
- Status: Accepted (baseline confirmed 2026-12-18)
- Decision owner: Mohamed

## Context

Many businesses will share one platform. A bug or manipulated ID must not expose another business's customers, imports, exports, reports, jobs, or future AI results.

## Requirements and constraints

Strong isolation; affordable operation for small businesses; manageable migrations and backups; protection across APIs, imports, exports, search, jobs, and reports.

## Decision

Recommendation awaiting Mohamed's decision: shared database and schema, business ID on business-owned records, application membership/permission checks, PostgreSQL Row-Level Security, and constraints preventing cross-business relationships.

## Reasoning

This gives defense in depth with one migration and operations path. If application code misses a filter, database policy should still block other businesses' rows.

## Alternatives considered

- **Schema per business:** clearer separation, but migrations, monitoring, and schema drift multiply. It would win for fewer, larger tenants or differing schemas.
- **Database per business:** strongest isolation and separate restore, but highest cost and operational complexity. It would win for regulated or enterprise tenants paying for dedicated infrastructure.
- **Shared schema with application checks only:** simplest, but one missed filter can leak data. It would win only for a prototype without real tenant risk.

## Consequences and trade-offs

Every table, index, query, import, export, and background job must carry verified business context. Row-Level Security must be tested with connection pooling and jobs.

## Security and scalability implications

This is the central data-leak prevention decision. Isolation tests are release blockers for business-scoped features.

## Impact on future development

A large or regulated tenant could move to dedicated infrastructure later if a real requirement appears.

## Related decisions and documents

[Security](../SECURITY.md), [ADR-0005](ADR-0005-membership-model.md)
