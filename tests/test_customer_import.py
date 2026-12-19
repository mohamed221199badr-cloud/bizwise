import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FILES_DIR", str(tmp_path / "files"))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-upload-tests")
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    src = Path(__file__).resolve().parents[1] / "src"
    monkeypatch.chdir(src)
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))

    from helpers.config import get_settings

    get_settings.cache_clear()
    from db.session import Base, get_db
    from main import app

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
        token = test_client.post("/api/v1/auth/register", json={
            "email": "owner@example.com", "password": "strong-password", "display_name": "Owner"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        business = test_client.post("/api/v1/businesses", headers=headers, json={
            "name": "Upload Shop", "slug": "upload-shop"}).json()["business"]
        yield test_client, tmp_path / "files", headers, business["id"]

    app.dependency_overrides.clear()
    get_settings.cache_clear()


def test_welcome(client):
    test_client, _, headers, business_id = client
    response = test_client.get("/api/v1/")
    assert response.status_code == 200
    assert response.json() == {"signal": "app_welcome", "app_name": "BIZWISE", "app_version": "0.1"}


def test_upload_csv_success(client):
    test_client, files_dir, headers, business_id = client
    response = test_client.post(
        f"/api/v1/customer-files/upload/{business_id}",
        files={"file": ("customers.csv", b"name,phone\nAhmed,0100\n", "text/csv")}, headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["signal"] == "file_upload_success"
    assert body["file_id"].endswith("_customers.csv")
    assert (files_dir / business_id / body["file_id"]).exists()


def test_upload_rejects_unsupported_type(client):
    test_client, _, headers, business_id = client
    response = test_client.post(
        f"/api/v1/customer-files/upload/{business_id}",
        files={"file": ("notes.txt", b"hello", "text/plain")}, headers=headers,
    )
    assert response.status_code == 400
    assert response.json() == {"signal": "file_type_not_supported"}


def test_upload_rejects_path_traversal_business_id(client):
    test_client, _, headers, business_id = client
    response = test_client.post(
        "/api/v1/customer-files/upload/..%2Fsecret",
        files={"file": ("customers.csv", b"name\nAhmed\n", "text/csv")}, headers=headers,
    )
    assert response.status_code in {400, 403, 404}


def test_unknown_route_uses_response_signal(client):
    test_client, _, headers, business_id = client
    response = test_client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"signal": "route_not_found"}
