"""Generic order creation with required idempotency keys.

The order, its items/options, and the idempotency record are inserted in one
database transaction. The unique (business_id, idempotency_key) constraint is
the concurrency guard: simultaneous duplicates race to commit, one wins, and
the loser rolls back and replays the winner's stored response.
"""
import hashlib
import json

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from controllers.base_controller import BaseController
from helpers.logging_config import get_logger

logger = get_logger("orders.service")
from modules.catalog.models import Option, OptionGroup, Product, Variant
from modules.catalog.service import CatalogSelectionError, calculate_price_cents
from modules.orders.models import Order, OrderIdempotencyRecord, OrderItem, OrderItemOption
from modules.orders.schemas import OrderCreateRequest


class IdempotencyConflict(ValueError):
    pass


class OrderValidationError(ValueError):
    pass


def request_hash(payload: OrderCreateRequest, customer_user_id: str | None) -> str:
    canonical = json.dumps(
        {"customer_user_id": customer_user_id, "payload": payload.model_dump(mode="json")},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def order_payload(order: Order) -> dict:
    return {
        "id": order.id,
        "business_id": order.business_id,
        "customer_user_id": order.customer_user_id,
        "customer_name": order.customer_name,
        "customer_phone": order.customer_phone,
        "status": order.status.value,
        "total_cents": order.total_cents,
        "currency": order.currency,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "items": [{
            "id": item.id,
            "product_id": item.product_id,
            "variant_id": item.variant_id,
            "product_name": item.product_name_snapshot,
            "variant_name": item.variant_name_snapshot,
            "unit_price_cents": item.unit_price_cents,
            "quantity": item.quantity,
            "line_total_cents": item.line_total_cents,
            "options": [{
                "option_id": option.option_id,
                "group_name": option.group_name_snapshot,
                "option_name": option.option_name_snapshot,
                "price_delta_cents": option.price_delta_cents,
            } for option in item.options],
        } for item in order.items],
    }


def _existing_response(db: Session, business_id: str, key: str, expected_hash: str):
    record = db.scalar(select(OrderIdempotencyRecord).where(
        OrderIdempotencyRecord.business_id == business_id,
        OrderIdempotencyRecord.idempotency_key == key,
    ))
    if record is None:
        return None
    if record.request_hash != expected_hash:
        raise IdempotencyConflict("idempotency_key_conflict")
    return record.response_status, json.loads(record.response_body)


def create_order(db: Session, business_id: str, payload: OrderCreateRequest,
                 customer_user_id: str | None, idempotency_key: str):
    """Return (status_code, response_body). Raises on conflict/validation."""
    digest = request_hash(payload, customer_user_id)
    existing = _existing_response(db, business_id, idempotency_key, digest)
    if existing is not None:
        return existing

    order_items = []
    total_cents = 0
    currency = None
    for item_payload in payload.items:
        product = db.get(Product, item_payload.product_id)
        if product is None or product.business_id != business_id or not product.is_active:
            raise OrderValidationError("product_not_valid")
        if currency is None:
            currency = product.currency
        elif product.currency != currency:
            raise OrderValidationError("currency_not_valid")
        try:
            unit_price = calculate_price_cents(db, product, item_payload.variant_id, item_payload.option_ids)
        except CatalogSelectionError as exc:
            raise OrderValidationError(str(exc)) from exc
        variant = db.get(Variant, item_payload.variant_id) if item_payload.variant_id else None
        item = OrderItem(
            business_id=business_id,
            product_id=product.id,
            variant_id=variant.id if variant else None,
            product_name_snapshot=product.name,
            variant_name_snapshot=variant.name if variant else None,
            unit_price_cents=unit_price,
            quantity=item_payload.quantity,
            line_total_cents=unit_price * item_payload.quantity,
        )
        if item_payload.option_ids:
            options = db.scalars(select(Option).where(Option.id.in_(item_payload.option_ids))).all()
            groups = {group.id: group for group in db.scalars(select(OptionGroup).where(
                OptionGroup.id.in_([option.option_group_id for option in options]))).all()}
            for option in options:
                item.options.append(OrderItemOption(
                    business_id=business_id,
                    option_id=option.id,
                    group_name_snapshot=groups[option.option_group_id].name,
                    option_name_snapshot=option.name,
                    price_delta_cents=option.price_delta_cents,
                ))
        order_items.append(item)
        total_cents += item.line_total_cents

    order = Order(
        business_id=business_id,
        customer_user_id=customer_user_id,
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone.strip(),
        total_cents=total_cents,
        currency=currency,
        items=order_items,
    )
    db.add(order)
    db.flush()
    body = {"signal": "order_created", "order": order_payload(order)}
    db.add(OrderIdempotencyRecord(
        business_id=business_id,
        idempotency_key=idempotency_key,
        request_hash=digest,
        order_id=order.id,
        response_status=201,
        response_body=json.dumps(body, ensure_ascii=False),
    ))
    try:
        db.commit()
    except IntegrityError:
        logger.warning("order_idempotency_race business_id=%s", business_id)
        db.rollback()
        existing = _existing_response(db, business_id, idempotency_key, digest)
        if existing is not None:
            return existing
        raise
    return 201, body


def get_order(db: Session, business_id: str, order_id: str) -> Order | None:
    return db.scalar(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.options))
        .where(Order.id == order_id, Order.business_id == business_id)
    )


class OrderController(BaseController):
    """Controller facade inheriting shared behavior."""

    def create_order(self, db, business_id, payload, customer_user_id, idempotency_key):
        return create_order(db, business_id, payload, customer_user_id, idempotency_key)
