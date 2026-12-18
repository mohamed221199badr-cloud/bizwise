# API Contracts

> Status: proposed conventions only. No API has been implemented, and no endpoint below is a finalized contract.

## Principles

- API-first: web, Android, Telegram, integrations, and AI tools consume backend capabilities through documented APIs.
- Business rules and authorization stay on the backend.
- Versioned REST APIs with OpenAPI documentation are proposed.
- Consistent success and error formats.
- Pagination and filtering for list endpoints.
- Input validation on the server.
- Idempotency for sensitive write operations where appropriate.
- A clear deprecation policy before external clients depend on an API.

## Authorization rule

Every business-scoped request must verify:

1. The authenticated user identity.
2. The user's membership in the active business.
3. The role and permission for the requested action.

A client-supplied business ID is never sufficient by itself.

## First-slice API needs

The customers-only slice will need capabilities for:

- Business profile creation and retrieval.
- Customer file upload.
- Import preview and column mapping.
- Validation and duplicate-candidate review.
- Import approval or rejection.
- Manual customer creation.
- Customer list, search, and retrieval.
- Import history retrieval.

Exact paths, schemas, status codes, and error codes require design approval and must be documented here when finalized.

## Module APIs

Internal module contracts should be explicit application-service interfaces. External module route groups must follow platform-wide authentication, tenant-context, error, pagination, and authorization rules.
