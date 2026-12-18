# Requirements

## Product requirement

The platform must help a business discover whether data exists, understand its shape and quality, extract or capture it, clean and validate it, review uncertain records, and store approved records in a structured database.

## First vertical slice: customers only

Approved scope:

1. Create a business profile.
2. Upload Excel/CSV customer data.
3. Preserve the original source and import history.
4. Preview imported rows.
5. Map source columns to customer fields.
6. Normalize and validate records.
7. Report missing or invalid fields.
8. Detect possible duplicates without automatic merging.
9. Allow human approval or rejection.
10. Store approved customers in a structured database.
11. Allow manual customer creation through a simple configurable form.
12. Expose APIs to list, search, and retrieve customers.
13. Prove that one business cannot access another business's imports or customers.

## Functional requirements beyond the first slice

Future capabilities may include products/services, orders, payments, inventory, paper/document extraction, OCR, Telegram/POS capture, reporting, automation, and AI tools. Each requires its own approved scope and decision record before implementation.

## Non-functional requirements

- **Tenant isolation:** no cross-business data access through APIs, imports, exports, search, jobs, reports, or AI tools.
- **Authorization:** permissions are checked for the active business membership and role.
- **Traceability:** source, transformations, validation issues, review decisions, and approvals are auditable.
- **Data integrity:** invalid or unapproved import rows do not become trusted records.
- **Reversibility:** a bad import batch can be rejected or rolled back without destroying source data.
- **Usability:** capture workflows must be simple for employees with little technical experience.
- **Extensibility:** industries can differ without separate codebases or one untyped generic model.
- **Cost:** free tools only; no paid service or bank-card requirement.
- **Maintainability:** clear module boundaries, documented contracts, and automated tests.

## Constraints

- Mohamed is product owner, primary learner, and final decision-maker.
- The project is isolated from Mohamed's other projects.
- BIZWISE is a working name and may change.
- No implementation until the initial architecture and milestone design are agreed.
- No commit, push, merge, publish, or deployment without explicit approval.

## Explicitly excluded from the first slice

Products, orders, payments, inventory, OCR, Telegram, POS, AI extraction, advanced integrations, and a full industry-template engine.
