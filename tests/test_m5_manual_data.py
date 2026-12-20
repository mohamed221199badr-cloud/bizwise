import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.chdir(SRC)
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-m5-tests")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from modules.customers.service import normalize_phone  # noqa: E402


@pytest.fixture()
def setup(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/m5.db", connect_args={"check_same_thread": False})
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
        yield client, headers, business
    app.dependency_overrides.clear()


def test_phone_normalization():
    assert normalize_phone("0100 123-4567") == "01001234567"
    assert normalize_phone("٠١٠٠١٢٣٤٥٦٧") == "01001234567"
    assert normalize_phone("+20 100 123 4567") == "+201001234567"
    assert normalize_phone("00201001234567") == "+201001234567"


def test_customer_create_duplicate_warning_and_confirm(setup):
    client, headers, business = setup
    url = f"/api/v1/businesses/{business['id']}/customers"
    first = client.post(url, headers=headers, json={"name": "Mona", "phone": "0100 123-4567"})
    assert first.status_code == 201
    assert first.json()["customer"]["phone"] == "0100 123-4567"

    duplicate = client.post(url, headers=headers, json={"name": "Mona Sister", "phone": "٠١٠٠١٢٣٤٥٦٧"})
    assert duplicate.status_code == 409
    assert duplicate.json()["signal"] == "customer_duplicate_warning"
    assert duplicate.json()["existing_customers"][0]["name"] == "Mona"

    confirmed = client.post(url, headers=headers, json={
        "name": "Mona Sister", "phone": "01001234567", "confirm_duplicate": True,
        "address": "Cairo", "notes": "shared phone"})
    assert confirmed.status_code == 201

    search = client.get(url, headers=headers, params={"q": "0100123"})
    assert len(search.json()["customers"]) == 2
    by_name = client.get(url, headers=headers, params={"q": "Sister"})
    assert len(by_name.json()["customers"]) == 1

    customer_id = first.json()["customer"]["id"]
    updated = client.patch(f"{url}/{customer_id}", headers=headers, json={"address": "Giza"})
    assert updated.status_code == 200
    assert updated.json()["customer"]["address"] == "Giza"


def test_customer_isolation(setup):
    client, headers, business = setup
    other_token = client.post("/api/v1/auth/register", json={
        "email": "other@example.com", "password": "strong-password",
        "display_name": "Other"}).json()["access_token"]
    other = {"Authorization": f"Bearer {other_token}"}
    url = f"/api/v1/businesses/{business['id']}/customers"
    assert client.post(url, headers=other, json={"name": "X", "phone": "01009998888"}).status_code == 404
    assert client.get(url, headers=other).status_code == 404


def test_product_list_search_update(setup):
    client, headers, business = setup
    base = f"/api/v1/businesses/{business['id']}/products"
    burger = client.post(base, headers=headers, json={
        "name": "Burger", "slug": "burger", "base_price_cents": 10000}).json()["product"]
    client.post(base, headers=headers, json={
        "name": "Pizza", "slug": "pizza", "base_price_cents": 15000})

    listed = client.get(base, headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()["products"]) == 2
    searched = client.get(base, headers=headers, params={"q": "burg"})
    assert [p["name"] for p in searched.json()["products"]] == ["Burger"]

    updated = client.patch(f"{base}/{burger['id']}", headers=headers,
                           json={"base_price_cents": 11000, "is_active": False})
    assert updated.status_code == 200
    assert updated.json()["product"]["base_price_cents"] == 11000
    assert updated.json()["product"]["is_active"] is False
    public = client.get("/api/v1/public/businesses/ahmed-restaurant/catalog")
    assert [p["name"] for p in public.json()["products"]] == ["Pizza"]
