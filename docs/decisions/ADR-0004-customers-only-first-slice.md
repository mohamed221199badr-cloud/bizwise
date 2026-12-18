# ADR-0004: Customers-Only First Vertical Slice

- Date: 2026-12-18
- Status: Accepted
- Decision owner: Mohamed

## Context

The Data Foundation could begin with customers, customers plus products, or customers plus orders. A larger first slice would test more domain concepts but also multiply rules and failure paths.

## Requirements and constraints

Prove the full onboarding and capture pipeline safely; keep scope understandable; exclude OCR, orders, payments, inventory, Telegram, POS, AI extraction, and a full template engine.

## Decision

Build the first vertical slice around customers only: business profile, Excel/CSV upload, preserved source and import history, preview and mapping, validation, duplicate candidates, human review, approved customers, manual customer creation, customer APIs, and tenant-isolation tests.

## Reasoning

Customers prove source preservation, staging, mapping, validation, duplicates, review, approval, manual capture, APIs, and isolation with the smallest safe scope.

## Alternatives considered

- **Customers and products:** stronger catalog foundation, but adds pricing, units, categories, and product duplicates immediately. It would win if product data were the urgent pilot need.
- **Customers and orders:** closer to daily operations, but adds line items, totals, status, and customer/product dependencies before the data foundation is trusted. It would win only after customer and product records are reliable.

## Consequences and trade-offs

Products and orders are delayed. The pipeline design must remain general enough to add them without rewriting onboarding.

## Security and scalability implications

Customer data is sensitive, so tenant isolation, file safety, audit, and duplicate review are required from the first slice.

## Impact on future development

Later entities should reuse the staging, mapping, validation, review, provenance, and capture patterns proven here.

## Related decisions and documents

[Requirements](../REQUIREMENTS.md), [Testing](../TESTING.md), [ADR-0002](ADR-0002-data-foundation.md)
