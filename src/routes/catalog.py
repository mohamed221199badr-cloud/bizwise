from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from datetime import datetime, timezone
import json

from db.session import EventLog, get_db
from models import ResponseSignal
from modules.catalog.models import (
    Attribute, BusinessDomain, Category, Option, OptionGroup, Product,
    ProductAttribute, Variant, VariantAttributeValue,
)
from modules.catalog.schemas import (
    AttributeCreateRequest, CategoryCreateRequest, DomainActivateRequest,
    OptionGroupCreateRequest, PriceQuoteRequest, ProductUpdateRequest, ProductAttributeSetRequest,
    ProductCreateRequest, VariantCreateRequest,
)
from modules.catalog.service import CatalogSelectionError, calculate_price_cents, product_payloads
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
    return product_payloads(db, [product])[0]


@catalog_router.post("/businesses/{business_id}/domains")
def activate_domain(business_id, payload: DomainActivateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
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
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    if payload.category_id:
        category = db.get(Category, payload.category_id)
        if category is None or category.business_id != business_id:
            return error(ResponseSignal.CATEGORY_NOT_FOUND, 404)
    if db.scalar(select(Product).where(Product.business_id == business_id, Product.slug == payload.slug, Product.deleted_at.is_(None))):
        return error(ResponseSignal.PRODUCT_ALREADY_EXISTS, 409)
    try:
        product = Product(business_id=business_id, **payload.model_dump())
    except ValueError:
        return error(ResponseSignal.VALIDATION_FAILED, 422)
    db.add(product); db.commit(); db.refresh(product)
    return JSONResponse(status_code=201, content={"signal": ResponseSignal.PRODUCT_CREATED.value, "product": product_payload(db, product)})


@catalog_router.post("/businesses/{business_id}/attributes")
def create_attribute(business_id, payload: AttributeCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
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
def public_catalog(business_slug, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db)):
    business = db.scalar(select(Business).where(Business.slug == business_slug, Business.status == "active", Business.deleted_at.is_(None)))
    if business is None:
        return error(ResponseSignal.BUSINESS_NOT_FOUND, 404)
    categories = db.scalars(select(Category).where(Category.business_id == business.id, Category.is_active.is_(True), Category.deleted_at.is_(None)).order_by(Category.sort_order)).all()
    products = db.scalars(select(Product).where(Product.business_id == business.id, Product.is_active.is_(True), Product.deleted_at.is_(None)).order_by(Product.name).limit(limit).offset(offset)).all()
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.CATALOG_FOUND.value,
        "business": {"id": business.id, "name": business.name, "slug": business.slug},
        "categories": [{"id": c.id, "name": c.name, "slug": c.slug, "parent_id": c.parent_id} for c in categories],
        "products": product_payloads(db, products),
    })


@catalog_router.get("/businesses/{business_id}/products")
def list_products(business_id, q: str | None = Query(default=None, max_length=200),
                  limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                  current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id)
    if err:
        return err
    query = select(Product).where(Product.business_id == business_id, Product.deleted_at.is_(None))
    if q:
        query = query.where(Product.name.ilike(f"%{q.strip()}%"))
    products = db.scalars(query.order_by(Product.created_at.desc()).limit(limit).offset(offset)).all()
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.PRODUCT_LIST.value,
        "products": product_payloads(db, list(products))})


@catalog_router.patch("/businesses/{business_id}/products/{product_id}")
def update_product(business_id, product_id, payload: ProductUpdateRequest,
                   current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None or field == "description":
            setattr(product, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(product)
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.PRODUCT_UPDATED.value,
        "product": product_payload(db, product)})


@catalog_router.delete("/businesses/{business_id}/products/{product_id}")
def delete_product(business_id, product_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = get_owned_product(db, business_id, product_id)
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    product.deleted_at = datetime.now(timezone.utc)
    product.deleted_by = current_user.id
    db.commit()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.PRODUCT_DELETED.value, "product_id": product_id})


@catalog_router.get("/businesses/{business_id}/products/deleted")
def list_deleted_products(business_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    rows = db.scalars(select(Product).where(Product.business_id == business_id, Product.deleted_at.is_not(None))).all()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.PRODUCT_DELETED_LIST.value, "products": product_payloads(db, list(rows))})


@catalog_router.post("/businesses/{business_id}/products/{product_id}/restore")
def restore_product(business_id, product_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    product = db.scalar(select(Product).where(Product.id == product_id, Product.business_id == business_id, Product.deleted_at.is_not(None)))
    if product is None:
        return error(ResponseSignal.PRODUCT_NOT_FOUND, 404)
    conflict = db.scalar(select(Product).where(Product.business_id == business_id, Product.slug == product.slug, Product.deleted_at.is_(None), Product.id != product.id))
    if conflict is not None:
        return error(ResponseSignal.RESTORE_CONFLICT, 409)
    product.deleted_at = None
    product.deleted_by = None
    db.commit()
    db.refresh(product)
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.PRODUCT_RESTORED.value, "product": product_payload(db, product)})


@catalog_router.get("/businesses/{business_id}/activity")
def list_activity(business_id, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                  current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    _, err = require_role(db, current_user, business_id, write=True)
    if err:
        return err
    rows = db.scalars(select(EventLog).where(EventLog.business_id == business_id).order_by(EventLog.created_at.desc()).limit(limit).offset(offset)).all()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.ACTIVITY_LIST.value, "events": [{
        "id": r.id, "actor_user_id": r.actor_user_id, "entity_type": r.entity_type,
        "entity_id": r.entity_id, "action": r.action,
        "before": json.loads(r.before_values) if r.before_values else None,
        "after": json.loads(r.after_values) if r.after_values else None,
        "request_id": r.request_id, "created_at": r.created_at.isoformat(),
    } for r in rows]})
