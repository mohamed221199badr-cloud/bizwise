# System Architecture

Modular monolith: one FastAPI deployable, clear internal modules, PostgreSQL, shared platform core, domain-specific modules/models. Business ID is the tenant ownership boundary. Application authorization plus PostgreSQL Row-Level Security protect tenant data. No microservices until a measured need exists.

Initial modules: identity/memberships, businesses/profiles, domains, restaurant menu, orders, data acquisition. Modules communicate through explicit service interfaces, not by reaching into each other's tables casually.
