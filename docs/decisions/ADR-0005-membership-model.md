# ADR-0005: One User, Many Businesses, Role per Membership

- Date: 2026-12-18
- Status: Accepted
- Decision owner: Mohamed

## Context

An owner may run two shops, an accountant may serve five businesses, and a representative may work for two distributors. Each person wants one login but needs different permissions in each business.

## Requirements and constraints

One identity per person; separate role per business; removal from one business must not affect another; server-side membership verification on every business-scoped request.

## Decision

One user identity may belong to many businesses through separate memberships. Each membership carries the role for that business. The server verifies identity, membership, and role for the active business and never trusts a client-supplied business ID alone.

## Reasoning

This models reality correctly and prevents an admin role in one business from becoming access to every business.

## Alternatives considered

- **One user, one business:** simplest, but forces duplicate accounts and fragments audit history. It would win for a single-company internal tool.
- **Separate account per business:** strong separation, but poor user experience and duplicated identity. It would win under strict legal identity separation.

## Consequences and trade-offs

Every request needs verified active-business context, and cross-business authorization tests are mandatory.

## Security and scalability implications

Membership checks are a primary tenant-isolation control. Role checks must be scoped to the membership, never global by default.

## Impact on future development

Invitations, accountant access, multi-branch ownership, and future Android/Telegram clients can reuse the same identity model.

## Related decisions and documents

[Security](../SECURITY.md), [ADR-0006](ADR-0006-tenant-isolation.md)
