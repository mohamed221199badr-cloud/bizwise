# Architecture

> Status: proposed architecture for discussion. No application code exists yet. Accepted and proposed decisions are distinguished in the [decision register](decisions/README.md).

## Conceptual layers

```mermaid
flowchart TD
    A[Data sources: Excel, CSV, paper, forms, APIs] --> B[Data acquisition]
    B --> C[Data processing: mapping, cleaning, validation, review]
    C --> D[Business data foundation]
    D --> E[Business operations]
    E --> F[Intelligence and automation]
```

These are conceptual boundaries, not separate deployable services.

## Proposed deployment shape

A modular monolith is proposed initially: one deployable backend with strict internal module boundaries and documented contracts. Microservices are not justified yet.

See [ADR-0003](decisions/ADR-0003-modular-monolith.md), which is still Proposed.

## Proposed modules

| Module | Responsibility | Status |
|---|---|---|
| Platform Core | Businesses, users, memberships, roles, settings, module activation, audit | Proposed boundary |
| Data Foundation | Onboarding, staging, mapping, validation, review, operational capture | Accepted direction |
| CRM | Customer profiles, contacts, interactions, follow-ups | Future/proposed |
| Sales | Orders, invoices, discounts, sales lifecycle | Future/proposed |
| Payments | Payments, allocation, balances, statements | Future/proposed |
| Inventory | Products, stock movements, balances, alerts | Future/proposed |
| Analytics | Read-oriented reports and aggregates | Future/proposed |
| AI | Permission-aware tools, summaries, evaluation | Future/proposed |
| Integration | Telegram, webhooks, external APIs, import/export adapters | Future/proposed |

Module boundaries are not final. A module must not depend on another module's internal tables or private implementation.

## Communication

Inside a modular monolith, modules should communicate through in-process application-service contracts with explicit inputs, outputs, permissions, and errors. Internal HTTP calls are not required merely to imitate microservices.

External clients use versioned REST APIs documented with OpenAPI, subject to the API decision process in [API_CONTRACTS.md](API_CONTRACTS.md).

## Core data flow

```mermaid
flowchart LR
    A[Source] --> B[Preserved original]
    B --> C[Staging records]
    C --> D[Mapping and normalization]
    D --> E[Validation and duplicate candidates]
    E --> F[Human review]
    F --> G[Approved business records]
```

Operational capture follows a shorter path: employee action, server-side validation, duplicate check, then trusted record creation. Both paths converge on the same domain model and authorization rules.
