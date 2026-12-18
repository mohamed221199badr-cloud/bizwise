# ADR-0011: M2 Identity and Business Profile

Status: Accepted and implemented locally (18 December 2026). Not committed or pushed yet.

## Context
An owner creates a restaurant; another person must not claim or edit it. The server must verify who is asking before checking their role in a business. One user may belong to many businesses with a different role in each.

## Decision
- Email + password authentication with Argon2id password hashing (`argon2-cffi` default).
- Short-lived JWT access tokens (HS256, 60 minutes by default), signed with `JWT_SECRET_KEY` from environment. Identity comes only from the verified JWT `sub`; client-submitted user IDs, roles, and permissions are never trusted.
- Optional Google login: `POST /api/v1/auth/google` verifies a Google ID token server-side against Google's tokeninfo endpoint and the configured `GOOGLE_CLIENT_ID` audience, requiring a verified email. Disabled with `google_login_not_configured` until `GOOGLE_CLIENT_ID` is set. Google users link by `google_sub`, then verified email.
- Entities: `users`, `businesses`, `business_memberships` (unique business+user, role owner/admin/member). Creating a business creates the creator's owner membership in the same transaction.
- Every business read/write checks membership server-side. Non-members receive `business_not_found` (no existence leak). Members may read; only owner/admin may update.
- All responses use the ResponseSignal method: `JSONResponse(status_code=..., content={"signal": ResponseSignal.<NAME>.value, ...})`.
- Alembic migration `9a1187fa12ee` creates the three tables.

## Alternatives
- Phone + OTP: natural for small businesses, but SMS costs money and adds a provider dependency; rejected for now, may return later.
- Google only: less password risk, but excludes non-Google users and depends on one provider; added as an option instead of the only path.
- Temporary fake user: fastest, but teaches the wrong security boundary and would need rebuild; rejected.
- Server sessions/cookies: good for browser-only apps; JWT fits web, Android, and Telegram API clients better.
- bcrypt: solid, but Argon2id is the modern memory-hard recommendation.

## Consequences
- Password reset, email verification, refresh tokens, rate limiting, and membership invitations are still owed before real users.
- `JWT_SECRET_KEY` must be a long random secret in every real environment; the default is development-only.
- Live PostgreSQL migration still needs verification when Docker/PostgreSQL is available; tests run on SQLite.

## Verification
Full test suite: 10 passed, 1 warning. Tests cover Argon2id hash format, register/login/me, wrong password, business creation with owner role, non-member isolation, member read with different role, member update forbidden, and Google disabled until configured.
