import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.chdir(SRC)
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-m3-tests-only")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_owner_business(client, email="owner@example.com", slug="ahmed-restaurant"):
    token = client.post("/api/v1/auth/register", json={
        "email": email, "password": "strong-password", "display_name": "Owner"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    business = client.post("/api/v1/businesses", headers=headers, json={
        "name": "Ahmed Restaurant", "slug": slug}).json()["business"]
    return headers, business


def test_restaurant_catalog_with_option_rules_and_price(client):
    headers, business = make_owner_business(client)
    bid = business["id"]
    assert client.post(f"/api/v1/businesses/{bid}/domains", headers=headers,
                       json={"domain_key": "restaurant"}).status_code == 201
    category = client.post(f"/api/v1/businesses/{bid}/categories", headers=headers,
                           json={"name": "Grills", "slug": "grills"}).json()["category"]
    product = client.post(f"/api/v1/businesses/{bid}/products", headers=headers, json={
        "name": "Burger", "slug": "burger", "category_id": category["id"],
        "base_price_cents": 10000, "currency": "EGP"}).json()["product"]
    group = client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/option-groups",
                        headers=headers, json={
                            "name": "Size", "is_required": True, "min_select": 1, "max_select": 1,
                            "options": [{"name": "Regular", "price_delta_cents": 0},
                                        {"name": "Large", "price_delta_cents": 2000}]}).json()["option_group"]

    public = client.get("/api/v1/public/businesses/ahmed-restaurant/catalog")
    assert public.status_code == 200
    options = public.json()["products"][0]["option_groups"][0]["options"]
    large_id = [o for o in options if o["name"] == "Large"][0]["id"]

    quote = client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/price-quote",
                        headers=headers, json={"option_ids": [large_id]})
    assert quote.json() == {"signal": "price_quoted", "price_cents": 12000, "currency": "EGP"}

    missing_required = client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/price-quote",
                                   headers=headers, json={"option_ids": []})
    assert missing_required.status_code == 400
    assert missing_required.json() == {"signal": "option_selection_not_valid"}


def test_clothing_variants_attributes_and_tenant_isolation(client):
    headers, business = make_owner_business(client, "shop@example.com", "clothing-shop")
    bid = business["id"]
    attribute = client.post(f"/api/v1/businesses/{bid}/attributes", headers=headers, json={
        "name": "Material", "slug": "material", "value_type": "text"}).json()["attribute"]
    product = client.post(f"/api/v1/businesses/{bid}/products", headers=headers, json={
        "name": "Classic Shirt", "slug": "classic-shirt", "base_price_cents": 50000}).json()["product"]
    assert client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/attributes",
                       headers=headers, json={"attribute_id": attribute["id"], "value_text": "Cotton"}).status_code == 200
    variant = client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/variants",
                          headers=headers, json={"name": "Red L", "sku": "SHIRT-RED-L", "price_cents": 55000,
                                                 "attribute_values": {attribute["id"]: "Cotton"}})
    assert variant.status_code == 201

    quote = client.post(f"/api/v1/businesses/{bid}/products/{product['id']}/price-quote",
                        headers=headers, json={"variant_id": variant.json()["variant"]["id"]})
    assert quote.json()["price_cents"] == 55000

    other_headers, _ = make_owner_business(client, "other@example.com", "other-shop")
    denied = client.post(f"/api/v1/businesses/{bid}/products", headers=other_headers, json={
        "name": "Hack", "slug": "hack", "base_price_cents": 1})
    assert denied.status_code == 404


def test_controllers_inherit_base_controller():
    from controllers.base_controller import BaseController
    from controllers.business_workspace import BusinessWorkspace
    from controllers.customer_file_intake import CustomerFileIntake
    from controllers.storage_base import StorageBase

    assert issubclass(StorageBase, BaseController)
    assert issubclass(BusinessWorkspace, BaseController)
    assert issubclass(CustomerFileIntake, BaseController)
    controller = CustomerFileIntake()
    assert len(controller.random_token()) == 12
    response = controller.signal_response(__import__("models").ResponseSignal.FILE_VALIDATED)
    assert response.status_code == 200


def test_package_init_exports_make_imports_easy():
    from controllers import BaseController, CustomerFileIntake
    from helpers import get_settings
    from modules import Business, User
    from modules.catalog import CatalogController, Product, ProductCreateRequest

    assert issubclass(CustomerFileIntake, BaseController)
    assert CatalogController is not None
    assert get_settings() is not None
    assert User is not None and Business is not None
    assert Product is not None and ProductCreateRequest is not None
