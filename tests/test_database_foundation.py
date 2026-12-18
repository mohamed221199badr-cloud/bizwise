import os, sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.environ["DATABASE_URL"] = "sqlite://"

from fastapi.testclient import TestClient
from main import app

def test_database_health_ok():
    response = TestClient(app).get("/api/v1/health/database")
    assert response.status_code == 200
    assert response.json() == {"signal": "database_connection_success"}

def test_default_database_url_is_postgresql(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from helpers.config import Settings
    assert Settings().DATABASE_URL.startswith("postgresql+psycopg://")
