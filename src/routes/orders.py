import uuid

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from db.session import get_db
from helpers.logging_config import get_logger

logger = get_logger("orders")
from models import ResponseSignal
from modules.identity import Business, Membership, MembershipRole
from modules.orders.models import Order, OrderItem, OrderStatus
from modules.orders.schemas import OrderCreateRequest, OrderStatusUpdateRequest
from modules.orders.service import IdempotencyConflict, OrderValidationError, create_order, get_order, order_payload
from modules.security import get_current_user, get_optional_user

orders_router = APIRouter(prefix="/api/v1", tags=["api_v1", "orders"])

ALLOWED_TRANSITIONS = {
    OrderStatus.NEW: {OrderStatus.ACCEPTED, OrderStatus.CANCELLED},
    OrderStatus.ACCEPTED: {OrderStatus.IN_PROGRESS, OrderStatus.CANCELLED},
    OrderStatus.IN_PROGRESS: {OrderStatus.READY, OrderStatus.CANCELLED},
    OrderStatus.READY: {OrderStatus.COMPLETED, OrderStatus.CANCELLED},
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
}


def error(signal, code):
    return JSONResponse(status_code=code, content={"signal": signal.value})


def require_membership(db, user, business_id, write=False):
    membership = db.scalar(select(Membership).where(
        Membership.user_id == user.id, Membership.business_id == business_id))
    if membership is None:
        return error(ResponseSignal.BUSINESS_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    if write and membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return error(ResponseSignal.FORBIDDEN, status.HTTP_403_FORBIDDEN)
    return None


@orders_router.post("/businesses/{business_id}/orders")
def place_order(business_id, payload: OrderCreateRequest,
                idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
                current_user=Depends(get_optional_user), db: Session = Depends(get_db)):
    if not idempotency_key:
        return error(ResponseSignal.IDEMPOTENCY_KEY_REQUIRED, status.HTTP_400_BAD_REQUEST)
    try:
        key = str(uuid.UUID(idempotency_key))
    except ValueError:
        return error(ResponseSignal.IDEMPOTENCY_KEY_REQUIRED, status.HTTP_400_BAD_REQUEST)
    business = db.get(Business, business_id)
    if business is None or business.status != "active":
        return error(ResponseSignal.BUSINESS_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    try:
        status_code, body = create_order(
            db, business_id, payload,
            current_user.id if current_user else None, key)
    except IdempotencyConflict:
        logger.warning("idempotency_conflict business_id=%s", business_id)
        return error(ResponseSignal.IDEMPOTENCY_KEY_CONFLICT, status.HTTP_409_CONFLICT)
    except OrderValidationError:
        logger.warning("order_validation_failed business_id=%s", business_id)
        return error(ResponseSignal.ORDER_NOT_VALID, status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=status_code, content=body)


@orders_router.get("/businesses/{business_id}/orders")
def list_orders(business_id, limit: int = Query(default=50, ge=1, le=200),
                offset: int = Query(default=0, ge=0),
                current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id)
    if err:
        return err
    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.options))
        .where(Order.business_id == business_id)
        .order_by(Order.created_at.desc())
        .limit(limit).offset(offset)
    ).all()
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.ORDER_LIST.value,
        "orders": [order_payload(order) for order in orders],
    })


@orders_router.get("/businesses/{business_id}/orders/{order_id}")
def read_order(business_id, order_id, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id)
    if err:
        return err
    order = get_order(db, business_id, order_id)
    if order is None:
        return error(ResponseSignal.ORDER_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.ORDER_FOUND.value, "order": order_payload(order)})


@orders_router.patch("/businesses/{business_id}/orders/{order_id}/status")
def update_order_status(business_id, order_id, payload: OrderStatusUpdateRequest,
                        current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    err = require_membership(db, current_user, business_id, write=True)
    if err:
        return err
    order = get_order(db, business_id, order_id)
    if order is None:
        return error(ResponseSignal.ORDER_NOT_FOUND, status.HTTP_404_NOT_FOUND)
    try:
        new_status = OrderStatus(payload.status)
    except ValueError:
        return error(ResponseSignal.ORDER_STATUS_NOT_VALID, status.HTTP_400_BAD_REQUEST)
    if new_status not in ALLOWED_TRANSITIONS[order.status]:
        return error(ResponseSignal.ORDER_STATUS_NOT_VALID, status.HTTP_400_BAD_REQUEST)
    order.status = new_status
    db.commit()
    db.refresh(order)
    return JSONResponse(status_code=200, content={
        "signal": ResponseSignal.ORDER_UPDATED.value, "order": order_payload(order)})
