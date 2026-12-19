import os
import sys
import threading
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.chdir(SRC)
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-m4-tests")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from modules.orders.models import Order, OrderIdempotencyRecord  # noqa: E402
from modules.orders.schemas import OrderCreateRequest  # noqa: E402
from modules.orders.service import create_order  # noqa: E402


@pytest.fixture()
def setup(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path}/orders.db",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        token = client.post("/api/v1/auth/register", json={
            "email": "owner@example.com", "password": "strong-password",
            "display_name": "Owner"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        business = client.post("/api/v1/businesses", headers=headers, json={
            "name": "Ahmed Restaurant", "slug": "ahmed-restaurant"}).json()["business"]
        product = client.post(f"/api/v1/businesses/{business['id']}/products", headers=headers, json={
            "name": "Burger", "slug": "burger", "base_price_cents": 10000}).json()["product"]
        client.post(f"/api/v1/businesses/{business['id']}/products/{product['id']}/option-groups",
                    headers=headers, json={
                        "name": "Size", "is_required": True, "min_select": 1, "max_select": 1,
                        "options": [{"name": "Regular", "price_delta_cents": 0},
                                    {"name": "Large", "price_delta_cents": 2000}]})
        catalog = client.get("/api/v1/public/businesses/ahmed-restaurant/catalog").json()
        large_id = [o for o in catalog["products"][0]["option_groups"][0]["options"]
                    if o["name"] == "Large"][0]["id"]
        yield client, headers, business, product, large_id, TestingSession
    app.dependency_overrides.clear()


def payload(product, large_id, quantity=2):
    return {
        "customer_name": "Guest Customer",
        "customer_phone": "01001234567",
        "items": [{"product_id": product["id"], "option_ids": [large_id], "quantity": quantity}],
    }


def test_first_success_and_retry_returns_original(setup):
    client, headers, business, product, large_id, _ = setup
    key = str(uuid.uuid4())
    first = client.post(f"/api/v1/businesses/{business['id']}/orders",
                        headers={"Idempotency-Key": key}, json=payload(product, large_id))
    assert first.status_code == 201
    assert first.json()["order"]["total_cents"] == 24000
    assert first.json()["order"]["status"] == "new"
    assert first.json()["order"]["items"][0]["options"][0]["option_name"] == "Large"

    retry = client.post(f"/api/v1/businesses/{business['id']}/orders",
                        headers={"Idempotency-Key": key}, json=payload(product, large_id))
    assert retry.status_code == 201
    assert retry.json() == first.json()

    orders = client.get(f"/api/v1/businesses/{business['id']}/orders", headers=headers)
    assert len(orders.json()["orders"]) == 1


def test_missing_key_and_different_payload_conflict(setup):
    client, _, business, product, large_id, _ = setup
    missing = client.post(f"/api/v1/businesses/{business['id']}/orders", json=payload(product, large_id))
    assert missing.status_code == 400
    assert missing.json() == {"signal": "idempotency_key_required"}

    key = str(uuid.uuid4())
    assert client.post(f"/api/v1/businesses/{business['id']}/orders",
                       headers={"Idempotency-Key": key}, json=payload(product, large_id)).status_code == 201
    conflict = client.post(f"/api/v1/businesses/{business['id']}/orders",
                           headers={"Idempotency-Key": key}, json=payload(product, large_id, quantity=1))
    assert conflict.status_code == 409
    assert conflict.json() == {"signal": "idempotency_key_conflict"}


def test_duplicate_simultaneous_requests_create_one_order(setup):
    _, _, business, product, large_id, TestingSession = setup
    key = str(uuid.uuid4())
    request = OrderCreateRequest(**payload(product, large_id))
    results, errors = [], []

    def worker():
        db = TestingSession()
        try:
            results.append(create_order(db, business["id"], request, None, key))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)
        finally:
            db.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert len(results) == 2
    assert results[0][1]["order"]["id"] == results[1][1]["order"]["id"]
    db = TestingSession()
    assert len(db.scalars(select(Order)).all()) == 1
    assert len(db.scalars(select(OrderIdempotencyRecord)).all()) == 1
    db.close()


def test_rollback_then_retry_succeeds(setup):
    _, _, business, product, large_id, TestingSession = setup
    key = str(uuid.uuid4())
    bad = OrderCreateRequest(**{
        "customer_name": "Guest", "customer_phone": "01001234567",
        "items": [{"product_id": product["id"], "option_ids": [], "quantity": 1}],
    })
    db = TestingSession()
    with pytest.raises(Exception):
        create_order(db, business["id"], bad, None, key)
    db.rollback()
    assert db.scalars(select(Order)).all() == []
    assert db.scalars(select(OrderIdempotencyRecord)).all() == []
    db.close()

    db = TestingSession()
    status_code, body = create_order(db, business["id"], OrderCreateRequest(**payload(product, large_id)), None, key)
    db.close()
    assert status_code == 201
    assert body["order"]["total_cents"] == 24000


def test_owner_status_flow_and_isolation(setup):
    client, headers, business, product, large_id, _ = setup
    created = client.post(f"/api/v1/businesses/{business['id']}/orders",
                          headers={"Idempotency-Key": str(uuid.uuid4())},
                          json=payload(product, large_id)).json()["order"]
    jump = client.patch(f"/api/v1/businesses/{business['id']}/orders/{created['id']}/status",
                        headers=headers, json={"status": "completed"})
    assert jump.status_code == 400
    accepted = client.patch(f"/api/v1/businesses/{business['id']}/orders/{created['id']}/status",
                            headers=headers, json={"status": "accepted"})
    assert accepted.status_code == 200
    assert accepted.json()["order"]["status"] == "accepted"
