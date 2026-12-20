# ADR-0015: Audit event log and soft delete

Status: Accepted (Mohamed, 20 Dec 2026)

## Context
Owners need to know who changed or deleted a record, recover mistakes, and keep a history AI tools can later read through permission checks.

## Decision
- Scope: every entity (users, businesses, memberships, catalog, orders, customers).
- Event log beside current tables; not full event sourcing, not a plain generic audit table.
- Soft delete with restore and deleted list; deleted rows free unique values, restore fails on conflict and the owner resolves it.
- Capture: automatic SQLAlchemy ORM listeners on session flush, so no write path forgets an event. Event and change commit in one transaction.
- Event fields: business, actor, entity type/id, action, before/after values, request ID, time. Password hashes and secrets never enter events.
- Owner/admin read the activity timeline; events kept forever.

## Alternatives
- Full event sourcing: strongest history, largest rebuild; deferred, event log keeps the door open.
- Explicit service calls: richer names, forgotten paths lose history.
- Database triggers: catch manual SQL, hardest to test, actor context awkward.
- Hard delete: clean tables, broken references, painful restore.

## Consequences
- Normal queries must filter deleted rows; partial unique indexes apply uniqueness to active rows only.
- Event storage grows forever; retention revisit only with a real cost signal.
- AI reads events only through the same owner/admin permission checks.
