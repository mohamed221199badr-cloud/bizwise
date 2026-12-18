# Learning Notes

## Identity, membership, and role

Identity answers: who is this person? Membership answers: which businesses may this person enter? Role answers: what may this person do inside one business? Separating these ideas prevents an admin role in one business from becoming access to every business.

## Why staging exists

Imported data is untrusted. Staging keeps raw rows separate from approved business records so errors, duplicates, and uncertain values can be reviewed before they pollute trusted data.

## Defense in depth

Tenant isolation should not depend on one filter in one query. Application authorization, database constraints, Row-Level Security, audit logs, and isolation tests protect different failure paths.

## Modular monolith

A modular monolith is one deployable system with strict internal boundaries. It avoids premature microservice complexity while preserving seams for later extraction if a real scaling or organizational need appears.

## Typed core versus custom fields

Core concepts that drive money, workflow, search, or reporting need typed fields and constraints. Industry differences can begin as configurable fields and forms. Making everything generic weakens validation and querying; hard-coding every industry creates separate codebases.

## Decision discipline

For each major decision, record the concrete scenario, options, costs, when each alternative wins, failure cases, consequences, and interview question. The goal is not only to choose correctly, but to be able to defend why.
