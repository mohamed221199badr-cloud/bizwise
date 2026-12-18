# ADR-0003: Modular Monolith Initially

- Date: 2026-12-18
- Status: Accepted (baseline confirmed 2026-12-18)
- Decision owner: Mohamed

## Context

The platform needs independent business modules and future scalability, but it is being built by a solo learner with free tools and no proven scaling requirement.

## Requirements and constraints

Clear module boundaries; transactional consistency; low operational cost; testability; possible later extraction of selected modules.

## Decision

Recommendation awaiting Mohamed's explicit approval: start with one deployable modular monolith, strict internal module contracts, and one primary database. Do not introduce microservices prematurely.

## Reasoning

A modular monolith keeps deployment, debugging, and transactions simple while preserving seams for later extraction when a real technical or business reason appears.

## Alternatives considered

- **Microservices now:** independent deployment and scaling, but adds network failure, distributed transactions, observability, and operational cost. It would win with proven scale or separate teams.
- **Unstructured monolith:** fastest initially, but boundaries collapse and future extraction becomes painful. It would win only for a throwaway prototype.

## Consequences and trade-offs

Module discipline must be enforced through contracts, tests, and reviews; the deployment shape alone does not create modularity.

## Security and scalability implications

One deployable system reduces operational attack surface initially. Tenant isolation still requires application and database controls.

## Impact on future development

Selected modules may be extracted later through their documented contracts if justified.

## Related decisions and documents

[Architecture](../ARCHITECTURE.md), [ADR-0008](ADR-0008-technology-stack.md)
