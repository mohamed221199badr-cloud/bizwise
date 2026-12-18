# Security

> Status: security requirements and proposed controls. No security implementation exists yet.

## Identity, membership, and role

- Identity proves who the user is.
- Membership proves which businesses the user may enter.
- Role proves what the user may do inside one specific business.
- One user may belong to many businesses with a different role in each.

See [ADR-0005](decisions/ADR-0005-membership-model.md).

## Tenant isolation

Tenant isolation is still a pending decision. The recommendation is a shared database/schema with business IDs, application authorization checks, PostgreSQL Row-Level Security, and cross-business relationship constraints.

See [ADR-0006](decisions/ADR-0006-tenant-isolation.md). Do not implement it as accepted until Mohamed approves it.

## Required controls

- Server-side authentication and authorization on every business-scoped operation.
- Tenant context derived from verified membership, not trusted client input alone.
- Input validation for forms, APIs, imports, and file uploads.
- Safe file handling: type/size checks, isolated storage, and protection against malicious files and spreadsheet formula injection in exports.
- Audit logs for imports, approvals, rejections, permission changes, exports, and sensitive writes.
- Human confirmation for sensitive AI-assisted or automated write operations.
- Protection against prompt injection and unauthorized data access in future AI tools.
- No credentials in the repository, documentation, tests, or fixtures.
- No real customer data in tests or examples.

## Security testing

Tests must cover cross-business read/write attempts, role escalation, invalid import rows, duplicate handling, export isolation, background-job tenant context, and unauthorized API access.
