from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.session import get_db
from models import ResponseSignal
from modules.catalog.models import (
    Attribute, BusinessDomain, Category, Option, OptionGroup, Product,
    ProductAttribute, Variant, VariantAttributeValue,
)
from modules.catalog.schemas import (
    AttributeCreateRequest, CategoryCreateRequest, DomainActivateRequest,
    OptionGroupCreateRequest, PriceQuoteRequest, ProductAttributeSetRequest,
    ProductCreateRequest, VariantCreateRequest,
)
from modules.catalog.service import CatalogSelectionError, calculate_price_cents
from modules.identity import Business, Membership, MembershipRole
from modules.security import get_current_user

catalog_router = APIRouter(prefix="/api/v1", tags=["api_v1", "catalog"])


def error(signal, code):
    return JSONResponse(status_code=code, content={"signal": signal.value})


def require_role(db, user, business_id, write=False):
    membership = db.scalar(select(Membership).where(
        Membership.user_id == user.id, Membership.business_id == business_id))
    if membership is None:
        return None, error(ResponseSignal.BUSINESS_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    if write and membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return None, error(ResponseSignal.FORBIDDEN, status.HTTP_403_FORBIDDEN)
    return membership, None


def product_payload(db, product):
    variants = db.scalars(select(Variant).where(Variant.product_id == product.id, Variant.is_active.is_(True))).all()
    groups = db.scalars(select(OptionGroup).where(OptionGroup.product_id == product.id).order_by(OptionGroup.sort_order)).all()
    return {
        "id": product.id, "business_id": product.business_id, "category_id": product.category_id,
        "name": product.name, "slug": product.slug, "description": product.description,
        "product_type": product.product_type.value, "base_price_cents": product.base_price_cents,
        "currency": product.currency, "is_active": product.is_active,
        "variants": [{"id": v.id, "name": v.name, "sku": v.sku, "price_cents": v.price_cents} for v in variants],
        "option_groups": [{
            "id": g.id, "name": g.name, "is_required": g.is_required,
            "min_select": g.min_select, "max_select": g.max_select,
            "options": [{"id": o.id, "name": o.name, "price_delta_cents": o.price_delta_cents}
                        for o in db.scalars(select(Option).where(Option.option_group_id == g.id, Option.is_active.is_(True)).order_by(Option.sort_order)).all()],
        } for g in groups],
    }


@catalog_router.post("/businesses/{business_id}/domains")
def activate_domain(business_id, payload: DomainActivateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    existing = db.scalar(select(BusinessDomain).where(BusinessDomain.business_id == business_id, BusinessDomain.domain_key == payload.domain_key))
    if existing:
        return JSONResponse(status_code=200, content={"signal": ResponseSignal.DOMAIN_ACTIVATED.value, "domain_key": existing.domain_key})
    db.add(BusinessDomain(business_id=business_id, domain_key=payload.domain_key))
    db.commit()
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.DOMAIN_ACTIVATED.value, "domain_key": payload.domain_key})


@catalog_router.post("/businesses/{business_id}/categories")
def create_category(business_id, payload: CategoryCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    if payload.parent_id:
        parent = db.get(Category, payload.parent_id)
        if parent is None or parent.business_id != business_id:
            return error(ResponseSignal.CATEGORY_NOT_FOUND, 404)
    if db.scalar(select(Category).where(Category.business_id == business_id, Category.slug == payload.slug)):
        return error(ResponseSignal.CATEGORY_ALREADY_EXISTS, 409)
    category = Category(business_id=business_id, **payload.model_dump())
    db.add(category); db.commit(); db.refresh(category)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.CATEGORY_CREATED.value, "category": {"id": category.id, "name": category.name, "slug": category.slug, "parent_id": category.parent_id}})


@catalog_router.post("/businesses/{business_id}/products")
def create_product(business_id, payload: ProductCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    if payload.category_id:
        category = db.get(Category, payload.category_id)
        if category is None or category.business_id != business_id:
            return error(ResponseSignal.CATEGORY_NOT_FOUND, 404)
    if db.scalar(select(Product).where(Product.business_id == business_id, Product.slug == payload.slug)):
        return error(ResponseSignal.PRODUCT_ALREADY_EXISTS, 409)
    try:
        product = Product(business_id=business_id, **payload.model_dump())
    except ValueError:
        return error(ResponseSignal.VALIDATION_FAILED, 422)
    db.add(product); db.commit(); db.refresh(product)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.PRODUCT_CREATED.value, "product": product_payload(db, product)})


@catalog_router.post("/businesses/{business_id}/attributes")
def create_attribute(business_id, payload: AttributeCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    if db.scalar(select(Attribute).where(Attribute.business_id == business_id, Attribute.slug == payload.slug)):
        return error(ResponseSignal.ATTRIBUTE_ALREADY_EXISTS, 409)
    try:
        attribute = Attribute(business_id=business_id, **payload.model_dump())
    except ValueError:
        return error(ResponseSignal.VALIDATION_FAILED, 422)
    db.add(attribute); db.commit(); db.refresh(attribute)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.ATTRIBUTE_CREATED.value, "attribute": {"id": attribute.id, "name": attribute.name, "slug": attribute.slug, "value_type": attribute.value_type.value}})


def get_owned_product(db, business_id, product_id):
    product = db.get(Product, product_id)
    return product if product and product.business_id == business_id else None


@catalog_router.post("/businesses/{business_id}/products/{product_id}/attributes")
def set_product_attribute(business_id, product_id, payload: ProductAttributeSetRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    attribute = db.get(Attribute, payload.attribute_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    if attribute is None or attribute.business_id != business_id:
        return error(ResponseSignal.ATTRIBUTE_NOT_FOUND, 404)
    existing = db.scalar(select(ProductAttribute).where(ProductAttribute.product_id == product_id, ProductAttribute.attribute_id == attribute.id))
    if existing is None:
        existing = ProductAttribute(business_id=business_id, product_id=product_id, attribute_id=attribute.id)
        db.add(existing)
    existing.value_text, existing.value_number, existing.value_boolean = payload.value_text, payload.value_number, payload.value_boolean
    db.commit()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.PRODUCT_ATTRIBUTE_SET.value})


@catalog_router.post("/businesses/{business_id}/products/{product_id}/variants")
def create_variant(business_id, product_id, payload: VariantCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    if payload.sku and db.scalar(select(Variant).where(Variant.business_id == business_id, Variant.sku == payload.sku)):
        return error(ResponseSignal.VARIANT_ALREADY_EXISTS, 409)
    variant = Variant(business_id=business_id, product_id=product_id, name=payload.name, sku=payload.sku, price_cents=payload.price_cents)
    db.add(variant); db.flush()
    for attribute_id, value in payload.attribute_values.items():
        attribute = db.get(Attribute, attribute_id)
        if attribute is None or attribute.business_id != business_id:
            db.rollback()
            return error(ResponseSignal.ATTRIBUTE_NOT_FOUND, 404)
        db.add(VariantAttributeValue(business_id=business_id, variant_id=variant.id, attribute_id=attribute_id, value_text=value))
    db.commit(); db.refresh(variant)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.VARIANT_CREATED.value, "variant": {"id": variant.id, "name": variant.name, "sku": variant.sku, "price_cents": variant.price_cents}})


@catalog_router.post("/businesses/{business_id}/products/{product_id}/option-groups")
def create_option_group(business_id, product_id, payload: OptionGroupCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    group = OptionGroup(business_id=business_id, product_id=product_id, name=payload.name, is_required=payload.is_required, min_select=payload.min_select, max_select=payload.max_select, sort_order=payload.sort_order)
    db.add(group); db.flush()
    for option_payload in payload.options:
        db.add(Option(business_id=business_id, option_group_id=group.id, **option_payload.model_dump()))
    db.commit(); db.refresh(group)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.OPTION_GROUP_CREATED.value, "option_group": {"id": group.id, "name": group.name, "min_select": group.min_select, "max_select": group.max_select}})


@catalog_router.post("/businesses/{business_id}/products/{product_id}/price-quote")
def price_quote(business_id, product_id, payload: PriceQuoteRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    _, err = require_role(db, current_user, business_id)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    try:
        price = calculate_price_cents(db, product, payload.variant_id, payload.option_ids)
    except CatalogSelectionError:
        return error(ResponseSignal.OPTION_SELECTION_NOT_VALID, 400)
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.PRICE_QUOTED.value, "price_cents": price, "currency": product.currency})


@catalog_router.get("/public/businesses/{business_slug}/catalog")
def public_catalog(business_slug, db: Session = Depends(get_db)):
    business = db.scalar(select(Business).where(Business.slug == business_slug, Business.status == "active"))
    if business is None:
        return error(ResponseSignal.BUSINESS_NOT_FOUND, 404)
    categories = db.scalars(select(Category).where(Category.business_id == business.id, Category.is_active.is_(True)).order_by(Category.sort_order)).all()
    products = db.scalars(select(Product).where(Product.business_id == business.id, Product.is_active.is_(True)).order_by(Product.name)).all()
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.CATALOG_FOUND.value,
        "business": {"id": business.id, "name": business.name, "slug": business.slug},
        "categories": [{"id": c.id, "name": c.name, "slug": c.slug, "parent_id": c.parent_id} for c in categories],
        "products": [product_payload(db, p) for p in products],
    })
