# Agent and Developer Instructions

## Project identity

BIZWISE is a working name and may change. Do not hard-couple architecture, package names, or database design to the brand without approval.

BIZWISE is a two-sided modular business platform. The first prototype is one restaurant: owner profile/menu/orders and customer browse/order/status. Data Foundation remains a core requirement, beginning with manual user input.

## Current state

- Local implementation through mini-RAG Episode 7 concepts exists: architecture, controllers, routes, settings, and customer-file upload.
- Public GitHub repository exists: mohamed221199badr-cloud/bizwise, initial commit aa64037.
- M1 database foundation exists locally: PostgreSQL settings, SQLAlchemy, Alembic, health endpoint, Docker Compose, tests (6 passed, 1 warning; live PostgreSQL verification still owed). M2 identity/business profile exists locally (email+password+JWT, Argon2id, optional Google, User/Business/Membership). M3 generic catalog core exists locally (no restaurant-specific core tables). No orders or deployment exists yet.
- Confirmed baseline: modular monolith, FastAPI, PostgreSQL, business ID tenant boundary, application authorization plus Row-Level Security.
- Industry templates and detailed module boundaries still require explicit decisions where marked Proposed.

Read [docs/handover/CURRENT_STATE.md](docs/handover/CURRENT_STATE.md) for the verified snapshot.

## Required reading order

1. This file.
2. [README.md](README.md)
3. [docs/PROJECT_VISION.md](docs/PROJECT_VISION.md)
4. [docs/ROADMAP.md](docs/ROADMAP.md)
5. [docs/handover/CURRENT_STATE.md](docs/handover/CURRENT_STATE.md)
6. [docs/handover/NEXT_AGENT.md](docs/handover/NEXT_AGENT.md)
7. Relevant ADRs in [docs/decisions/](docs/decisions/README.md).
8. The actual code, once code exists. Never assume implementation details from documents alone.

## Non-negotiable rules

- Mohamed is product owner and final decision-maker.
- Do not make major architectural, product, security, data-model, or technology decisions silently.
- Never treat a Proposed ADR as approved.
- Keep this project isolated from Mohamed's other projects: no imported code, data, documentation, or decisions from them. General engineering method may transfer; project assets may not.
- Never silently overwrite or destroy original source data during import or cleaning.
- Preserve source files, import history, transformations, review decisions, and approved records.
- Never access business data without a verified membership for that business.
- Never trust a client-supplied business ID by itself.
- Use free tools only; do not introduce paid services or anything requiring a bank card.
- Do not commit, push, merge, publish, deploy, switch branches, rewrite Git history, or delete project data without Mohamed's explicit approval.
- Do not claim a test passed or a deployment succeeded unless it was actually run and verified.

## Decision process

For each major decision, teach and document:

1. A concrete scenario.
2. The problem, requirements, and constraints.
3. Every realistic option.
4. Why the recommended option is chosen.
5. What each alternative costs and when it would win.
6. Real-world failure cases.
7. Future consequences and security/scalability effects.
8. A likely interview question.
9. Mohamed's final decision.

Chat messages should stay short: summary, recommendation, and one decision. Full explanations belong in a PDF per major decision or milestone, with the durable decision recorded in an ADR.

The main conversation language is English to help Mohamed improve his English. Use Arabic with English only when he asks for an explanation or translation, and correct his English gently.

## ResponseSignal method

Every API response in the whole project follows the Episode 7 method Mohamed chose: `JSONResponse(status_code=..., content={"signal": ResponseSignal.<NAME>.value, ...})`. Add new fixed signals to `src/models/enums/ResponseEnums.py`; do not return free-text error messages from routes.

## Architecture principles

- Start small with a working vertical slice.
- Separate responsibilities clearly.
- Validate at system boundaries.
- Add complexity only when a real problem justifies it.
- Prefer a modular monolith initially; do not introduce microservices prematurely.
- Modules communicate through documented contracts, never through another module's internal implementation.
- Business rules belong on the backend, not in a web, Android, Telegram, or AI client.
- AI may use only approved, permission-aware business tools. It must not access the database without restriction or invent financial facts.

These principles guide proposals; they do not convert a Proposed ADR into an Accepted one.

## Documentation maintenance

When an approved decision or implementation detail changes, update in the same change:

- The relevant ADR, or create a new ADR.
- [docs/decisions/README.md](docs/decisions/README.md)
- [docs/DECISION_LOG.md](docs/DECISION_LOG.md)
- [docs/ROADMAP.md](docs/ROADMAP.md)
- [docs/handover/CURRENT_STATE.md](docs/handover/CURRENT_STATE.md)
- [docs/handover/NEXT_AGENT.md](docs/handover/NEXT_AGENT.md), when the next action changes.
- Any affected architecture, security, API, data-model, or testing document.

Never silently rewrite decision history. If an accepted decision changes, preserve its ADR, mark it Superseded, create a new ADR, and link both.

## Coding and testing expectations

Initial code exists under `src/` with tests under `tests/`. Keep changes small, run the full test suite, and document stack/layout/test-command changes when they evolve.

Every implemented slice must include tests for its acceptance criteria, authorization, tenant isolation, invalid input, and failure paths. Report actual test totals from real runs.

## Episode implementation gate

When Mohamed asks to implement an episode's terminology, do not implement immediately. First put him in the concrete situation, explain the problem, realistic options, costs, failure cases, and recommendation; wait for his decision, then implement only the agreed scope.

## Relationship to the course

BIZWISE is a completely different project. Borrow only terminology and engineering method, flexibly and in our own words. Do not follow the course literally, copy its wording, or force its sequence when BIZWISE needs a different order or additional capabilities. Add what our product requires, through Mohamed's decision gate.

- Book chapters: every chapter must explain every file, class, and function added or updated in that milestone — what it does, why it exists, and what breaks if removed.

- Logging rule (Mohamed, 19 Dec 2026): every response returned to the user is logged (info 2xx/3xx, warning 4xx, error 5xx) with method, path, status, signal, and duration; every try/except boundary logs its warning or error. Never log passwords, tokens, full phone numbers, or request bodies.
