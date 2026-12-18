# M3 Proposal — Generic Catalog & Product Management

Status: Approved and implemented locally. Not committed or pushed yet.

## Principle
BIZWISE is a general multi-tenant business platform. Restaurants are the first validation case, not the core model. Shared core contains no restaurant concepts (no menu_items table). Industry specifics live in domain extension tables added only when a real need appears.

## Module boundaries
- `modules/catalog/` — shared core: categories, products, attributes, variants, option groups, options, pricing rules. Depends only on identity (business + membership) for ownership and permission checks.
- `modules/domains/restaurant/` — later extension only (e.g. preparation time, kitchen station). Not in M3 unless a field proves necessary.
- Orders (M4) will consume catalog through a public service interface: resolve product/variant/options, validate selection rules, snapshot name and price. Orders never read catalog tables directly.

## Proposed data model
All tenant-owned tables carry `business_id`; composite uniqueness prevents cross-business references.

- `business_domains(id, business_id, domain_key, status, unique(business_id, domain_key))` — a business activates restaurant/clothing/pharmacy/distribution; multiple allowed.
- `categories(id, business_id, parent_id nullable, name, slug, sort_order, is_active, unique(business_id, slug))` — one level of nesting is enough for M3.
- `products(id, business_id, category_id nullable, name, slug, description, product_type[physical|service|digital], base_price_cents, currency, is_active, unique(business_id, slug))`
- `attributes(id, business_id, name, slug, value_type[text|number|boolean|choice], unique(business_id, slug))` — descriptive facts (material, dosage form, brand).
- `product_attributes(product_id, attribute_id, value_text, value_number, value_boolean)` — typed value columns, exactly one set; validated server-side. Not free-form JSON for core facts.
- `variants(id, product_id, business_id, sku nullable, name, price_cents nullable, is_active, unique(business_id, sku))` — sellable combinations (size L + red). Variant price overrides base price when set.
- `variant_attribute_values(variant_id, attribute_id, value_text)` — which attribute values define this variant.
- `option_groups(id, business_id, product_id, name, is_required, min_select, max_select, sort_order)` — customer choices with rules.
- `options(id, option_group_id, business_id, name, price_delta_cents, is_active, sort_order)`
- Pricing: integer minor units (`price_cents`) + ISO currency per product. Final price = variant price or base price + sum(option deltas), always computed server-side. Price lists, discounts, taxes are later modules, not M3.

## How the same design serves four industries
- Restaurant: category=Grills, product=Burger, option group=Size (required, exactly 1), options=Regular +0 / Large +2000, option group=Sauces (max 2). No variants needed.
- Clothing: category=Shirts, product=Classic Shirt, attributes=material/color, variants=Red-L / Blue-M with SKUs and own prices.
- Pharmacy: category=Pain relief, product=Paracetamol, attributes=strength/form, variants=500mg tablets / syrup. Prescription rules later as domain extension, not core.
- Distributor: category=Beverages, product=Cola crate, variants=12-pack / 24-pack, attributes=brand/volume. Customer-specific pricing later as price-list module.

## Alternatives
1. Generic core + domain extensions (recommended): one reusable catalog, typed extensions only when needed. Cost: slightly more tables now.
2. One generic table with JSONB for everything: fastest start, weak validation, painful queries and migrations later. Rejected for core facts; JSONB allowed only for genuine tenant customization.
3. Separate tables per industry (menu_items, garments, medicines): clear per industry, massive duplication of categories/pricing/options logic. Rejected.
4. Full EAV for everything: maximum flexibility, poor integrity and performance, hard to maintain. Rejected; attributes are bounded and typed.

## M3 scope if approved
Categories CRUD, products CRUD, attributes + product attributes, variants, option groups + options, public catalog read by business slug (active items only), membership/role checks on writes, ResponseSignal everywhere, Alembic migration, tests for tenant isolation, option-rule validation, and server-side price calculation.

## Open decisions for Mohamed
1. Approve generic core + domain extensions?
2. Variants in M3, or option groups only first?
3. Public catalog read without login (recommended for customer browsing)?
