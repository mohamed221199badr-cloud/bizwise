# ADR-0013: Required Idempotency Key for Order Creation

Status: Accepted by Mohamed and implemented locally (18 December 2026). Not committed, pushed, or deployed.

## Context
A customer can tap Place order, the network can hang, and the customer taps again. Without protection the business receives duplicate orders. Mohamed also decided: guest and account ordering both allowed; simple generic order statuses; technical decisions also require his approval.

## Decision
- The client generates a UUID for every new order attempt and sends it in the `Idempotency-Key` header. The API requires it.
- Uniqueness is scoped by business: database unique constraint on `(business_id, idempotency_key)`.
- The server stores a SHA-256 hash of the canonical request payload plus customer user ID, the created order ID, and the original response status/body.
- Same key + same payload returns the original order and response. Same key + different payload returns HTTP 409 with signal `idempotency_key_conflict`.
- Order, items, item options, and idempotency record are inserted in one transaction and committed atomically. Concurrent duplicates race on the unique constraint; the loser rolls back and replays the winner's stored response.
- Orders are generic: optional customer user ID plus name/phone snapshot, product/variant/option name and price snapshots, server-calculated totals, generic statuses new/accepted/in_progress/ready/completed/cancelled with guarded transitions. No restaurant-specific logic.

## Alternatives
- No protection: simplest, duplicate orders in real use. Rejected.
- Client timestamp deduplication: clocks differ, retries look new. Rejected.
- In-memory deduplication: lost on restart, not shared across workers. Rejected.
- Database unique constraint with stored response (chosen): durable, concurrent-safe, replayable.

## Consequences and limitations
- Clients must generate and reuse the same UUID when retrying the same attempt, and generate a new UUID for a genuinely new order.
- Idempotency records are kept indefinitely for now; a retention/expiry policy is future work.
- Live PostgreSQL concurrency was not verified on the build machine; tests use SQLite with real unique constraints and simultaneous threads.
