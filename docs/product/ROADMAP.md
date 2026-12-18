# Implementation Roadmap

## M0 — Repository assessment and decisions
Problem: avoid building on contradictions. Build: assessment, vision, MVP, architecture, ADRs. Test: docs match inspected code; links valid.

## M1 — Database foundation
Problem: orders must persist safely. Build: PostgreSQL, SQLAlchemy, Alembic, settings, health check. Alternatives: SQLite (simpler, weaker RLS/concurrency), MongoDB (flexible, weaker relational integrity). Test: migration up/down, connection test.

## M2 — Identity and business profile
Problem: owner needs a tenant boundary. Build: users, businesses, memberships, owner creates restaurant profile. Test: owner can create/read own business; another user cannot edit it.

## M3 — Restaurant domain and menu
Problem: customer needs something to order. Build: activate restaurant domain, menu item CRUD, public menu read. Test: unavailable items cannot be ordered; menu belongs to one business.

## M4 — Customer order path
Problem: smallest complete two-sided path. Build: place order, server recalculates total, persist order/items, owner retrieves order, basic status updates. Test: end-to-end order, wrong-business access denied, price snapshot preserved.

## M5 — Manual data acquisition
Problem: businesses with no data need a starting point. Build: manual customer/menu input forms/APIs with validation and duplicate warnings. Test: invalid input rejected, duplicate candidate shown, no silent overwrite.

## M6 — CSV/Excel acquisition
Problem: existing files are messy. Build: preserved upload, preview, suggested mapping, human confirmation, review staging, approved import. Test: original unchanged, invalid rows reported, only approved rows become records.

## M7 — Documents and integrations
Problem: paper and legacy systems hold data. Build progressively: document extraction with review, then ERP/CRM/POS connectors. Test: provenance retained, uncertain fields require confirmation.

## M8 — Analytics and AI
Problem: trusted data can now support insight. Build: reporting first, AI only through permission-aware tools. Test: tenant-scoped answers, audit logs, no unrestricted DB access.
