# ADR-0002: Data-First Direction and Data Foundation

- Date: 2026-12-18
- Status: Accepted
- Decision owner: Mohamed

## Context

Small and medium-sized businesses may have messy Excel/CSV files, paper records, knowledge only in employees' memories, or no data-collection process. Building ERP features first would automate unreliable or nonexistent data.

## Requirements and constraints

Support multiple collection paths; preserve source data; clean and validate with human review; create one trusted structured destination; keep the first slice small.

## Decision

The first major component is the Data Foundation, with two complementary capabilities: Data Onboarding for existing information and Operational Data Capture for new information. Both converge on the same trusted domain model and authorization rules.

## Reasoning

Data is the prerequisite for operations, reporting, automation, and AI. Onboarding creates the initial database; operational capture keeps it alive.

## Alternatives considered

- **ERP/operations first:** familiar modules, but assumes reliable data already exists. It would win for businesses with a mature database.
- **Import utility only:** smaller, but fails businesses with paper, memory-only knowledge, or no capture process.
- **AI extraction first:** attractive, but uncertain accuracy and cost make it unsafe as the foundation. It may assist later with human review.

## Consequences and trade-offs

The platform must invest early in staging, provenance, validation, duplicate review, and audit. This delays broad business features but creates trustworthy data for them.

## Security and scalability implications

Source preservation, staging, review, and audit reduce silent corruption. File handling and tenant isolation require dedicated security controls.

## Impact on future development

CRM, sales, payments, inventory, analytics, integrations, and AI can build on trusted records instead of inventing separate data paths.

## Related decisions and documents

[Data Foundation](../DATA_FOUNDATION.md), [ADR-0004](ADR-0004-customers-only-first-slice.md)
