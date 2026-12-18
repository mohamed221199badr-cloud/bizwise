# ADR-0008: Initial Technology Stack

- Date: 2026-12-18
- Status: Accepted (baseline confirmed 2026-12-18)
- Decision owner: Mohamed

## Context

The project needs a learnable, free, maintainable stack for a modular API-first platform. No code exists yet, and Mohamed has not finalized every technology choice.

## Requirements and constraints

Free tools only; no bank card; strong validation; relational integrity; migrations; automated tests; future web/Android/Telegram clients; AI integration without coupling it to core logic.

## Decision

Proposed stack awaiting explicit approval: Python, FastAPI, Pydantic, SQLAlchemy, PostgreSQL, Alembic, and Pytest for the backend; React as a possible later web client; Docker/Docker Compose and GitHub for development and delivery when justified.

## Reasoning

This stack matches Mohamed's existing Python/FastAPI experience, supports typed validation and relational data, and keeps the first slice focused on architecture rather than learning many new tools at once.

## Alternatives considered

- **Django:** batteries included and productive, but its conventions may hide decisions Mohamed wants to learn explicitly. It would win if rapid admin/CRUD delivery mattered more than explicit architecture study.
- **Node.js/TypeScript backend:** strong web ecosystem, but splits Mohamed's focus from Python/AI strengths. It would win if the team were primarily TypeScript-based.
- **SQLite first:** simplest local start, but weaker fit for multi-tenant concurrency and Row-Level Security. It would win for a single-user prototype.

## Consequences and trade-offs

PostgreSQL and migrations add setup discipline. Framework choices must not leak into domain logic more than necessary.

## Security and scalability implications

Typed validation, database constraints, and tenant-isolation controls support security. Dependencies and file-upload libraries require careful review.

## Impact on future development

API-first design allows React, Android, Telegram, and AI tools to be added without moving business rules into clients.

## Related decisions and documents

[Architecture](../ARCHITECTURE.md), [ADR-0003](ADR-0003-modular-monolith.md), [ADR-0006](ADR-0006-tenant-isolation.md)
