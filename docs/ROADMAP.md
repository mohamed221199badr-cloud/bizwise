# Roadmap

## Completed

- Product vision revised to start from data rather than ERP.
- Four starting data scenarios identified.
- Greenfield, isolated project direction approved.
- Customers-only first vertical slice approved.
- Membership model approved: one user, many businesses, separate role per business.
- Documentation and handover system created locally.

No application functionality is implemented yet.

## Current milestone

**Data Foundation design — customers-only first slice**

Immediate design decisions still required:

1. Tenant-isolation strategy.
2. Typed customer core fields versus configurable custom fields.
3. Authentication and first-slice roles/permissions.
4. Duplicate identity and merge rules.
5. Source-file storage, retention, and access rules.
6. Final technology stack and repository setup.
7. Industry-template model.

## Upcoming milestones

Subject to approval and learning from the first slice:

1. Implement the customers-only Data Foundation slice.
2. Add products/services onboarding and capture.
3. Add orders and payments.
4. Add paper/document extraction and OCR where feasible.
5. Add operational capture channels such as Telegram or POS.
6. Add CRM, sales, collections, and inventory capabilities.
7. Add analytics, automation, and permission-aware AI tools.
8. Expand web and Android clients.

## Dependencies

Implementation depends on the pending architecture decisions above and Mohamed's approval of the first milestone design. Repository creation, commit, push, and deployment each require explicit approval.
