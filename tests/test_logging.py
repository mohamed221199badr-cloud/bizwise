import json
import logging
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.chdir(SRC)
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-logging-tests")

from helpers.logging_config import JsonFormatter  # noqa: E402
from main import app  # noqa: E402


@app.get("/api/v1/__test_boom")
def _boom():
    raise RuntimeError("boom")


def _records(caplog):
    return [r for r in caplog.records if r.name.startswith("bizwise")]


def test_every_response_is_logged(caplog):
    with caplog.at_level(logging.INFO, logger="bizwise"):
        with TestClient(app, raise_server_exceptions=False) as client:
            ok = client.get("/api/v1/")
            missing = client.get("/api/v1/does-not-exist")
    assert ok.status_code == 200
    assert missing.status_code == 404
    records = _records(caplog)
    assert any(r.levelno == logging.INFO and getattr(r, "status", None) == 200 for r in records)
    # Ordinary client error: info, not warning.
    assert any(r.levelno == logging.INFO and getattr(r, "status", None) == 404 for r in records)
    assert not any(r.levelno == logging.WARNING and getattr(r, "status", None) == 404 for r in records)
    assert all("password" not in r.getMessage().lower() for r in records)


def test_security_status_logs_warning_with_security_flag(caplog):
    with caplog.at_level(logging.INFO, logger="bizwise"):
        with TestClient(app, raise_server_exceptions=False) as client:
            denied = client.get("/api/v1/auth/me")
    assert denied.status_code == 401
    records = [r for r in _records(caplog) if getattr(r, "status", None) == 401]
    assert records
    assert all(r.levelno == logging.WARNING for r in records)
    assert all(getattr(r, "security", None) is True for r in records)


def test_500_logs_error_with_request_id_and_header_matches(caplog):
    with caplog.at_level(logging.INFO, logger="bizwise"):
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/__test_boom",
                                  headers={"X-Request-ID": "test-request-123"})
    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "test-request-123"
    records = _records(caplog)
    errors = [r for r in records if r.levelno == logging.ERROR]
    assert errors
    assert all(getattr(r, "request_id", "") == "test-request-123" for r in records)
    # JSON line carries the required fields.
    line = json.loads(JsonFormatter().format(errors[0]))
    assert line["request_id"] == "test-request-123"
    assert line["level"] == "error"
    assert line["route"] == "/api/v1/__test_boom"
    assert "exception" in line


def test_request_id_generated_when_absent(caplog):
    with caplog.at_level(logging.INFO, logger="bizwise"):
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/")
    header_id = response.headers["X-Request-ID"]
    assert header_id
    records = _records(caplog)
    assert records
    assert all(getattr(r, "request_id", "") == header_id for r in records)


def test_business_id_on_interior_and_response_lines(caplog):
    with caplog.at_level(logging.INFO, logger="bizwise"):
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/businesses/biz-123/customers")
    assert response.status_code == 401
    records = _records(caplog)
    assert records
    assert all(getattr(r, "business_id", "") == "biz-123" for r in records)
    assert any(getattr(r, "security", None) is True for r in records)
