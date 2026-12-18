# Initial Data Model

- users(id, email, password_hash, display_name, created_at)
- businesses(id, owner_user_id, name, slug, description, status, created_at)
- business_memberships(id, business_id, user_id, role, unique(business_id,user_id))
- business_domains(id, business_id, domain_key, status, unique(business_id,domain_key))
- menu_items(id, business_id, name, description, price_cents, currency, is_available, created_at)
- orders(id, business_id, customer_user_id, status, total_cents, currency, created_at)
- order_items(id, order_id, menu_item_id, item_name_snapshot, unit_price_cents, quantity, line_total_cents)

Money uses integer minor units. Order items snapshot name/price so later menu edits do not rewrite history. Tenant-owned tables carry business_id; composite foreign keys/unique constraints should prevent cross-business references where practical.
