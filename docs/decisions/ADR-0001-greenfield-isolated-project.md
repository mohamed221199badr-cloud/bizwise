# ADR-0001: Greenfield, Isolated Project with Later Pilot

- Date: 2026-12-18
- Status: Accepted
- Decision owner: Mohamed

## Context

The platform could evolve an existing business system, start completely separately, or start clean and later validate against one real workflow. Existing live systems must not be endangered.

## Requirements and constraints

Protect live work and real data; avoid inheriting accidental architecture; still validate against a real workflow; keep code, data, documentation, and decisions separate from other projects.

## Decision

Build a clean greenfield core first. Later, validate it with one real workflow as a pilot in its own isolated setup. Do not evolve or reuse an existing project codebase as the foundation, and do not touch live systems during development.

## Reasoning

This protects existing operations, gives the platform a deliberate architecture, and still forces it to prove itself against reality instead of remaining abstract.

## Alternatives considered

- **Greenfield, reference only:** safest isolation, but weaker real-world validation. It would win if no suitable pilot exists.
- **Evolve an existing codebase:** faster apparent start, but inherits coupling and company-specific assumptions and risks live work. It would win only if that codebase were already a clean multi-business platform, which has not been established.

## Consequences and trade-offs

Initial progress may look slower because foundations are explicit. In return, boundaries, tests, and documentation can be designed deliberately.

## Security and scalability implications

Isolation reduces accidental data exposure and prevents changes to live systems. Pilot data must remain isolated unless Mohamed explicitly decides otherwise.

## Impact on future development

Future pilots and migrations require explicit approval and their own safety plan.

## Related decisions and documents

[ADR-0002](ADR-0002-data-foundation.md), [ADR-0004](ADR-0004-customers-only-first-slice.md)
