# BIZWISE Foundation Assessment — 2026-12-18

## 1. Current repository assessment
Public repo: mohamed221199badr-cloud/bizwise, initial commit aa64037. Local code: FastAPI app with welcome route and customer-file upload route; settings; intake/storage controllers; intake signals; 4 tests passing, 1 warning. No database, authentication, business profile, menu, orders, or frontend yet. Dependencies: FastAPI, Uvicorn, python-multipart, python-dotenv, pydantic-settings, aiofiles. Main contradiction: existing docs/code emphasize customers/file upload, while the confirmed prototype is two-sided restaurant ordering with manual input first. Resolution: keep upload code as a later acquisition module; do not delete it; build restaurant path first.

## 2. Product vision and MVP
Two-sided platform for owners and platform users. MVP: one restaurant; owner profile/menu/orders; customer browse/menu/order/status; PostgreSQL persistence.

## 3. Architecture
Modular monolith, FastAPI, PostgreSQL, shared core, domain modules, business ID tenant boundary, app authorization + RLS, free/open-source first.

## 4. Initial database model
users, businesses, business_memberships, business_domains, menu_items, orders, order_items. Money in integer minor units; order items snapshot name and price.

## 5. Data acquisition roadmap
Manual input → CSV/Excel → documents/images → ERP/CRM/POS integrations → analytics/AI. Preserve raw source and provenance; human confirmation for uncertain data.

## 6. Security
Membership/role authorization per business, RLS second wall, explicit public reads, boundary validation, cross-tenant denial tests.

## 7. Milestones
M0 assessment/docs; M1 PostgreSQL/SQLAlchemy/Alembic; M2 identity/business; M3 restaurant/menu; M4 order path; M5 manual acquisition; M6 CSV/Excel review import; M7 documents/integrations; M8 analytics/AI.

## 8. Risks and unresolved decisions
Authentication method, public customer identity vs guest ordering, currency/locale, order status list, deployment target, file storage, and whether menu categories/options enter MVP. Recommendation: keep MVP without categories/options/payments/delivery.

## 9. Recommended first implementation task
M1 only: add PostgreSQL configuration, SQLAlchemy session, Alembic, and a database health check with tests. No business tables until M1 is verified and approved.
