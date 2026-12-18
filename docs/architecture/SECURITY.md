# Security and Tenant Isolation

Authenticate users, authorize by membership and role for the active business, and never trust a client-supplied business ID alone. PostgreSQL Row-Level Security is the second wall. Public profile/menu reads are explicit exceptions; owner/order data is private. Validate at API boundaries, hash passwords with a modern algorithm, keep secrets out of Git, log security-relevant actions, and test cross-tenant access denial.
