# ADR-0007: Hybrid Industry Templates with Customization

- Date: 2026-12-18
- Status: Proposed
- Decision owner: Mohamed

## Context

Restaurants, distributors, pharmacies, and service businesses need different fields and workflows. Separate codebases per industry are unmaintainable, while one enormous generic model weakens validation and querying.

## Requirements and constraints

Shared core concepts; industry extensions; owner customization without programming; versioned configuration; server-side validation and permissions; no silent template upgrades.

## Decision

Recommendation awaiting Mohamed's decision: hybrid industry templates. Core concepts remain typed domain models. Templates provide versioned fields, forms, categories, validation rules, and workflow states that a business copies and may customize within safe limits.

## Reasoning

This balances reuse and real business differences. Fields that become central to money, workflow, search, or reporting can later be promoted into the typed core through deliberate migration.

## Alternatives considered

- **Ready-made templates only:** fastest onboarding, but businesses cannot adapt important differences. It would win for a narrow, standardized industry.
- **Fully manual configuration:** maximum flexibility, but owners face a blank page and can create inconsistent models. It would win for expert administrators with unusual processes.
- **Everything generic/JSON:** flexible storage, but weak constraints, querying, reporting, and API contracts.

## Consequences and trade-offs

Template versioning, upgrade paths, dynamic-form validation, custom-field querying, and permission rules require careful design and tests.

## Security and scalability implications

Configuration must never bypass authorization or tenant isolation. Template changes require audit and explicit upgrade approval.

## Impact on future development

New industries can be added through templates and extensions before considering new modules or code forks.

## Related decisions and documents

[Data Model](../DATA_MODEL.md), [Architecture](../ARCHITECTURE.md)
