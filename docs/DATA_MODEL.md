# Data Model

> Status: conceptual model for the approved customers-only slice. No database schema has been implemented or finalized.

## Core concepts

| Concept | Meaning |
|---|---|
| Business | A tenant/company using the platform |
| User | One person's identity and login |
| Membership | Connection between a user and a business, carrying the role in that business |
| Customer | A trusted customer record belonging to one business |
| Source File | Preserved original uploaded file and its metadata |
| Import Batch | One onboarding attempt and its status/history |
| Staging Record | One raw imported row before approval |
| Validation Issue | A missing, invalid, or uncertain field or record problem |
| Duplicate Candidate | A possible match requiring human decision |
| Review Decision | Approval, rejection, or duplicate-resolution decision |
| Audit Event | Who did what, in which business, and when |

## Relationships

- A user may have many memberships.
- A business may have many memberships.
- Each membership belongs to one user and one business and carries one role for that business.
- Each customer belongs to exactly one business.
- Each import batch belongs to exactly one business.
- Each staging record belongs to one import batch.
- An approved staging record may create or link to one trusted customer, with provenance preserved.

## Integrity rules

- Business-owned records must carry an unambiguous business boundary.
- Relationships must not cross businesses.
- Unapproved staging records must not appear as trusted customers.
- Duplicate candidates require human decision; no silent merge.
- Original source data is preserved unchanged.
- Deletion, archival, retention, and merge rules require explicit decisions before implementation.

## Shared and industry-specific concepts

Customers, products/services, employees, orders, payments, and transactions are candidate shared concepts. Restaurant tables, pharmaceutical batches, manufacturing jobs, and delivery routes are industry-specific examples.

The boundary between typed core fields and configurable custom fields is not finalized. See [ADR-0007](decisions/ADR-0007-industry-templates.md).
