"""Public catalog service interface. Orders (M4) must use this, not catalog tables."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from modules.catalog.models import Option, OptionGroup, Product, Variant


class CatalogSelectionError(ValueError):
    pass


def calculate_price_cents(db: Session, product: Product, variant_id: str | None, option_ids: list[str]) -> int:
    price = product.base_price_cents
    if variant_id:
        variant = db.get(Variant, variant_id)
        if variant is None or variant.product_id != product.id or variant.business_id != product.business_id or not variant.is_active:
            raise CatalogSelectionError("variant_not_valid")
        if variant.price_cents is not None:
            price = variant.price_cents

    groups = db.scalars(select(OptionGroup).where(OptionGroup.product_id == product.id)).all()
    selected = {}
    if option_ids:
        options = db.scalars(select(Option).where(Option.id.in_(option_ids))).all()
        if len(options) != len(set(option_ids)):
            raise CatalogSelectionError("option_not_valid")
        for option in options:
            if option.business_id != product.business_id or not option.is_active:
                raise CatalogSelectionError("option_not_valid")
            selected.setdefault(option.option_group_id, []).append(option)

    group_ids = {group.id for group in groups}
    if set(selected) - group_ids:
        raise CatalogSelectionError("option_not_valid")

    for group in groups:
        count = len(selected.get(group.id, []))
        if count < group.min_select or count > group.max_select:
            raise CatalogSelectionError("option_selection_not_valid")
        price += sum(option.price_delta_cents for option in selected.get(group.id, []))
    if price < 0:
        raise CatalogSelectionError("price_not_valid")
    return price


class CatalogController(BaseController):
    """Controller facade over the catalog service, inheriting shared behavior."""

    def calculate_price_cents(self, db, product, variant_id, option_ids):
        return calculate_price_cents(db, product, variant_id, option_ids)


def product_payloads(db: Session, products: list[Product]) -> list[dict]:
    """Build payloads for many products in three bounded queries (no N+1)."""
    if not products:
        return []
    product_ids = [product.id for product in products]
    variants = db.scalars(select(Variant).where(
        Variant.product_id.in_(product_ids), Variant.is_active.is_(True))).all()
    groups = db.scalars(select(OptionGroup).where(
        OptionGroup.product_id.in_(product_ids)).order_by(OptionGroup.sort_order)).all()
    group_ids = [group.id for group in groups]
    options = db.scalars(select(Option).where(
        Option.option_group_id.in_(group_ids), Option.is_active.is_(True)
    ).order_by(Option.sort_order)).all() if group_ids else []

    variants_by_product: dict[str, list] = {}
    for variant in variants:
        variants_by_product.setdefault(variant.product_id, []).append(variant)
    options_by_group: dict[str, list] = {}
    for option in options:
        options_by_group.setdefault(option.option_group_id, []).append(option)
    groups_by_product: dict[str, list] = {}
    for group in groups:
        groups_by_product.setdefault(group.product_id, []).append(group)

    return [{
        "id": product.id, "business_id": product.business_id, "category_id": product.category_id,
        "name": product.name, "slug": product.slug, "description": product.description,
        "product_type": product.product_type.value, "base_price_cents": product.base_price_cents,
        "currency": product.currency, "is_active": product.is_active,
        "variants": [{"id": v.id, "name": v.name, "sku": v.sku, "price_cents": v.price_cents}
                     for v in variants_by_product.get(product.id, [])],
        "option_groups": [{
            "id": g.id, "name": g.name, "is_required": g.is_required,
            "min_select": g.min_select, "max_select": g.max_select,
            "options": [{"id": o.id, "name": o.name, "price_delta_cents": o.price_delta_cents}
                        for o in options_by_group.get(g.id, [])],
        } for g in groups_by_product.get(product.id, [])],
    } for product in products]
