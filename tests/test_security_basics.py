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
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-security-tests")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FILES_DIR", str(tmp_path / "files"))
    monkeypatch.setenv("CUSTOMER_FILE_MAX_MB", "1")
    from helpers.config import get_settings
    get_settings.cache_clear()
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
    get_settings.cache_clear()


def register(client, email):
    response = client.post("/api/v1/auth/register", json={
        "email": email, "password": "strong-password", "display_name": "User"})
    return response


def owner_business(client, email="owner@example.com", slug="secure-shop"):
    token = register(client, email).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    business = client.post("/api/v1/businesses", headers=headers, json={
        "name": "Secure Shop", "slug": slug}).json()["business"]
    return headers, business


def test_upload_rejected_without_auth(client):
    _, business = owner_business(client)
    response = client.post(f"/api/v1/customer-files/upload/{business['id']}",
                           files={"file": ("customers.csv", b"name\nAhmed\n", "text/csv")})
    assert response.status_code == 401
    assert response.json() == {"signal": "unauthorized"}


def test_upload_rejected_for_non_member(client):
    _, business = owner_business(client)
    token = register(client, "stranger@example.com").json()["access_token"]
    response = client.post(f"/api/v1/customer-files/upload/{business['id']}",
                           headers={"Authorization": f"Bearer {token}"},
                           files={"file": ("customers.csv", b"name\nAhmed\n", "text/csv")})
    assert response.status_code == 403
    assert response.json() == {"signal": "forbidden"}


def test_upload_over_size_limit_returns_413(client):
    headers, business = owner_business(client)
    big = b"name\n" + b"x" * (1024 * 1024 + 10)
    response = client.post(f"/api/v1/customer-files/upload/{business['id']}", headers=headers,
                           files={"file": ("customers.csv", big, "text/csv")})
    assert response.status_code == 413
    assert response.json() == {"signal": "file_size_exceeded"}


def test_missing_jwt_secret_fails_startup(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.chdir(SRC)
    from helpers.config import Settings
    with pytest.raises(Exception) as excinfo:
        Settings(_env_file=None)
    assert "JWT_SECRET_KEY" in str(excinfo.value)
    monkeypatch.setenv("JWT_SECRET_KEY", "dev-only-change-me-in-env")
    with pytest.raises(Exception):
        Settings(_env_file=None)


def test_rate_limit_returns_429(client):
    register(client, "limited@example.com")
    for _ in range(5):
        response = client.post("/api/v1/auth/login", json={
            "email": "limited@example.com", "password": "wrong-password"})
        assert response.status_code == 401
    response = client.post("/api/v1/auth/login", json={
        "email": "limited@example.com", "password": "wrong-password"})
    assert response.status_code == 429
    assert response.json() == {"signal": "rate_limited"}


def test_duplicate_email_returns_409(client):
    assert register(client, "dup@example.com").status_code == 201
    response = register(client, "dup@example.com")
    assert response.status_code == 409
    assert response.json() == {"signal": "user_already_exists"}


def test_public_catalog_pagination_respects_limit_and_offset(client):
    headers, business = owner_business(client, "catalog@example.com", "paged-shop")
    for index in range(3):
        client.post(f"/api/v1/businesses/{business['id']}/products", headers=headers, json={
            "name": f"Product {index}", "slug": f"product-{index}", "base_price_cents": 100})
    first = client.get("/api/v1/public/businesses/paged-shop/catalog?limit=2&offset=0")
    second = client.get("/api/v1/public/businesses/paged-shop/catalog?limit=2&offset=2")
    assert [p["slug"] for p in first.json()["products"]] == ["product-0", "product-1"]
    assert [p["slug"] for p in second.json()["products"]] == ["product-2"]
