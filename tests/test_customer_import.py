import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FILES_DIR", str(tmp_path / "files"))
    src = Path(__file__).resolve().parents[1] / "src"
    monkeypatch.chdir(src)
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))

    from helpers.config import get_settings

    get_settings.cache_clear()
    for name in list(sys.modules):
        if name == "main" or name.startswith(("routes", "controllers", "helpers", "models")):
            del sys.modules[name]

    from main import app

    with TestClient(app) as test_client:
        yield test_client, tmp_path / "files"

    get_settings.cache_clear()


def test_welcome(client):
    test_client, _ = client
    response = test_client.get("/api/v1/")
    assert response.status_code == 200
    assert response.json() == {"signal": "app_welcome", "app_name": "BIZWISE", "app_version": "0.1"}


def test_upload_csv_success(client):
    test_client, files_dir = client
    response = test_client.post(
        "/api/v1/customer-files/upload/business-1",
        files={"file": ("customers.csv", b"name,phone\nAhmed,0100\n", "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["signal"] == "file_upload_success"
    assert body["file_id"].endswith("_customers.csv")
    assert (files_dir / "business-1" / body["file_id"]).exists()


def test_upload_rejects_unsupported_type(client):
    test_client, _ = client
    response = test_client.post(
        "/api/v1/customer-files/upload/business-1",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    assert response.json() == {"signal": "file_type_not_supported"}


def test_upload_rejects_path_traversal_business_id(client):
    test_client, _ = client
    response = test_client.post(
        "/api/v1/customer-files/upload/..%2Fsecret",
        files={"file": ("customers.csv", b"name\nAhmed\n", "text/csv")},
    )
    assert response.status_code in {400, 404}


def test_unknown_route_uses_response_signal(client):
    test_client, _ = client
    response = test_client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"signal": "route_not_found"}
