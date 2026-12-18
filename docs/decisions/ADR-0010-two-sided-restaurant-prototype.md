# ADR-0010: Two-sided platform, restaurant prototype first

Date: 2026-12-18
Status: Accepted

## Context
BIZWISE must serve business owners and platform customers across many domains, but a broad first build would hide the core path.

## Decision
Build one restaurant prototype first: owner profile/menu/orders and customer browse/order/status, persisted in PostgreSQL.

## Alternatives
Customers-only data slice first (safer data focus, weaker two-sided proof); multi-domain marketplace first (too broad); separate app per domain (duplication).

## Consequences
The restaurant proves tenant ownership, public/private boundaries, and order integrity. Other domains reuse the core but keep domain-specific models.
