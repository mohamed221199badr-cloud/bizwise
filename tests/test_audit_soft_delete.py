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
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-audit-tests")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def setup(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/audit.db", connect_args={"check_same_thread": False})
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


def test_customer_soft_delete_restore_and_activity(setup):
    client, headers, business = setup
    url = f"/api/v1/businesses/{business['id']}/customers"
    customer = client.post(url, headers=headers, json={"name": "Mona", "phone": "01001234567"}).json()["customer"]

    deleted = client.delete(f"{url}/{customer['id']}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["signal"] == "customer_deleted"
    assert client.get(url, headers=headers).json()["customers"] == []
    deleted_list = client.get(f"{url}/deleted", headers=headers)
    assert len(deleted_list.json()["customers"]) == 1

    restored = client.post(f"{url}/{customer['id']}/restore", headers=headers)
    assert restored.status_code == 200
    assert len(client.get(url, headers=headers).json()["customers"]) == 1

    activity = client.get(f"/api/v1/businesses/{business['id']}/activity", headers=headers)
    assert activity.status_code == 200
    actions = [e["action"] for e in activity.json()["events"] if e["entity_type"] == "Customer"]
    assert "created" in actions and "soft_deleted" in actions and "restored" in actions
    assert all("password_hash" not in str(e) for e in activity.json()["events"])


def test_product_delete_reuse_slug_restore_conflict(setup):
    client, headers, business = setup
    url = f"/api/v1/businesses/{business['id']}/products"
    first = client.post(url, headers=headers, json={
        "name": "Burger", "slug": "burger", "base_price_cents": 10000}).json()["product"]
    assert client.delete(f"{url}/{first['id']}", headers=headers).status_code == 200

    second = client.post(url, headers=headers, json={
        "name": "Burger New", "slug": "burger", "base_price_cents": 12000})
    assert second.status_code == 201

    conflict = client.post(f"{url}/{first['id']}/restore", headers=headers)
    assert conflict.status_code == 409
    assert conflict.json()["signal"] == "restore_conflict"
