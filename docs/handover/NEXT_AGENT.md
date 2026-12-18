# Next Agent Guide

## What is this project?

A modular, API-first platform for small and medium-sized businesses with no ERP or reliable data collection. It starts with a Data Foundation, not automation or AI. BIZWISE is only a working name.

## Immediate objective

Complete the design decisions for the customers-only Data Foundation slice. Do not start implementation until Mohamed approves the design.

## Read first

1. [../../AGENTS.md](../../AGENTS.md)
2. [../../README.md](../../README.md)
3. [../PROJECT_VISION.md](../PROJECT_VISION.md)
4. [CURRENT_STATE.md](CURRENT_STATE.md)
5. [../ROADMAP.md](../ROADMAP.md)
6. [../decisions/README.md](../decisions/README.md)
7. Relevant ADRs before proposing architectural changes.

## Completed so far

- Vision and requirements documented.
- First slice approved: customers only.
- Membership model approved.
- Documentation and handover system created locally.
- No code, database, API, tests, repository, or deployment exists yet.

## Do next

1. Ask Mohamed to decide tenant isolation using the decision-teaching method.
2. Record the decision in ADR-0006 and update all registers and handover files.
3. Continue one decision at a time: customer fields, authentication/roles, duplicate rules, file retention, stack, templates.
4. Produce the full explanation PDF for the milestone when the design is agreed.
5. Implement only after explicit approval.

## Avoid

- Importing code, data, documentation, or decisions from Mohamed's other projects.
- Treating Proposed ADRs as approved.
- Building products, orders, payments, inventory, OCR, Telegram, POS, or AI into the first slice.
- Silently overwriting source data or auto-merging uncertain duplicates.
- Committing, pushing, merging, publishing, deploying, or deleting data without explicit approval.
- Claiming tests or deployment succeeded without real verification.

## Testing and documentation updates

Once code exists, run the documented test suite and report actual totals. Update ADRs, the decision register, decision log, roadmap, current state, and this guide whenever approved decisions or implementation status change.

## Immediate sequence

Tenant isolation is deferred, not rejected. Next step is the mini-RAG-style architecture skeleton for the customer-file feature, then controller logic, then its API route, using Episode 7 terminology. Do not start database implementation before Mohamed approves that stage.

Episodes 1–7 implementation is complete locally and tested. Next is Mohamed reviewing the summary, then Episode 8 file processing mapped to customer-file preview/processing; do not jump to database before its course stage unless Mohamed redirects.

Before implementing any future episode terminology, present the concrete situation and decision options to Mohamed and wait for his choice. Implementation starts only after that decision.

Course relationship correction: BIZWISE is completely different. Use terminology and engineering method flexibly, in our own words; do not adhere literally or reuse the author's wording. Add BIZWISE-specific capabilities when the product needs them, after Mohamed's decision.

Working rhythm confirmed by Mohamed: make decisions together first, then explain the resulting code, then produce/update the book chapter.
