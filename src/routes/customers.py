from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from datetime import datetime, timezone

from db.session import get_db
from helpers.logging_config import get_logger

logger = get_logger("customers")
from models import ResponseSignal
from modules.customers.models import Customer
from modules.customers.schemas import CustomerCreateRequest, CustomerUpdateRequest
from modules.customers.service import customer_payload, normalize_phone
from modules.identity import Membership, MembershipRole
from modules.security import get_current_user

customers_router = APIRouter(prefix="/api/v1", tags=["api_v1", "customers"])


def error(signal, code, **payload):
    return JSONResponse(status_code=code, content={"signal": signal.value, **payload})


def require_membership(db, user, business_id, write=False):
    membership = db.scalar(select(Membership).where(
        Membership.user_id == user.id, Membership.business_id == business_id))
    if membership is None:
        return error(ResponseSignal.BUSINESS_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    if write and membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return error(ResponseSignal.FORBIDDEN, status.HTTP_403_FORBIDDEN)
    return None


@customers_router.post("/businesses/{business_id}/customers")
def create_customer(business_id, payload: CustomerCreateRequest,
                    current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    normalized = normalize_phone(payload.phone)
    if not payload.confirm_duplicate:
        existing = db.scalars(select(Customer).where(
            Customer.business_id == business_id,
            Customer.phone_normalized == normalized, Customer.deleted_at.is_(None))).all()
        if existing:
            logger.warning("customer_duplicate_warning business_id=%s existing=%s", business_id, len(existing))
            return error(ResponseSignal.CUSTOMER_DUPLICATE_WARNING, status.HTTP_409_CONFLICT,
                         existing_customers=[customer_payload(c) for c in existing])
    customer = Customer(
        business_id=business_id, name=payload.name.strip(), phone=payload.phone.strip(),
        phone_normalized=normalized, email=payload.email, address=payload.address, notes=payload.notes)
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return JSONResponse(status_code=201, content={
        "signal": ResponseSignal.CUSTOMER_CREATED.value, "customer": customer_payload(customer)})


@customers_router.get("/businesses/{business_id}/customers")
def list_customers(business_id, q: str | None = Query(default=None, max_length=160),
                   limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                   current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id)
    if err:
        return err
    query = select(Customer).where(Customer.business_id == business_id, Customer.deleted_at.is_(None))
    if q:
        like = f"%{q.strip()}%"
        normalized_q = normalize_phone(q)
        conditions = [Customer.name.ilike(like)]
        if normalized_q.strip("+"):
            conditions.append(Customer.phone_normalized.ilike(f"%{normalized_q}%"))
        query = query.where(or_(*conditions))
    customers = db.scalars(query.order_by(Customer.created_at.desc()).limit(limit).offset(offset)).all()
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.CUSTOMER_LIST.value,
        "customers": [customer_payload(c) for c in customers]})


@customers_router.patch("/businesses/{business_id}/customers/{customer_id}")
def update_customer(business_id, customer_id, payload: CustomerUpdateRequest,
                    current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    customer = db.scalar(select(Customer).where(
        Customer.id == customer_id, Customer.business_id == business_id, Customer.deleted_at.is_(None)))
    if customer is None:
        return error(ResponseSignal.CUSTOMER_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"]:
        customer.name = data["name"].strip()
    if "phone" in data and data["phone"]:
        customer.phone = data["phone"].strip()
        customer.phone_normalized = normalize_phone(data["phone"])
    for field in ("email", "address", "notes"):
        if field in data:
            setattr(customer, field, data[field])
    db.commit()
    db.refresh(customer)
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.CUSTOMER_UPDATED.value, "customer": customer_payload(customer)})


@customers_router.delete("/businesses/{business_id}/customers/{customer_id}")
def delete_customer(business_id, customer_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    customer = db.scalar(select(Customer).where(Customer.id == customer_id, Customer.business_id == business_id, Customer.deleted_at.is_(None)))
    if customer is None:
        return error(ResponseSignal.CUSTOMER_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    customer.deleted_at = datetime.now(timezone.utc)
    customer.deleted_by = current_user.id
    db.commit()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.CUSTOMER_DELETED.value, "customer_id": customer_id})


@customers_router.get("/businesses/{business_id}/customers/deleted")
def list_deleted_customers(business_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    rows = db.scalars(select(Customer).where(Customer.business_id == business_id, Customer.deleted_at.is_not(None))).all()
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.CUSTOMER_DELETED_LIST.value, "customers": [customer_payload(c) for c in rows]})


@customers_router.post("/businesses/{business_id}/customers/{customer_id}/restore")
def restore_customer(business_id, customer_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    customer = db.scalar(select(Customer).where(Customer.id == customer_id, Customer.business_id == business_id, Customer.deleted_at.is_not(None)))
    if customer is None:
        return error(ResponseSignal.CUSTOMER_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    customer.deleted_at = None
    customer.deleted_by = None
    db.commit()
    db.refresh(customer)
    return JSONResponse(status_code=200, content={"signal": ResponseSignal.CUSTOMER_RESTORED.value, "customer": customer_payload(customer)})
