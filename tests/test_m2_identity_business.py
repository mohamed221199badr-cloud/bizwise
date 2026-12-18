import os
import sys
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
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-m2-tests-only")

from db.session import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from modules.identity import Membership, MembershipRole, User  # noqa: E402


@pytest.fixture()
def client_and_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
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
        yield client, TestingSession
    app.dependency_overrides.clear()


def register(client, email="ahmed@example.com"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "strong-password", "display_name": "Ahmed"},
    )


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_me_and_argon2id_hash(client_and_session):
    client, TestingSession = client_and_session
    response = register(client)
    assert response.status_code == 201
    assert response.json()["signal"] == "user_registered"
    token = response.json()["access_token"]

    with TestingSession() as db:
        user = db.scalar(select(User).where(User.email == "ahmed@example.com"))
        assert user.password_hash.startswith("$argon2id$")

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ahmed@example.com", "password": "strong-password"},
    )
    assert login.status_code == 200
    assert login.json()["signal"] == "login_success"

    me = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "ahmed@example.com"

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "ahmed@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401
    assert bad.json() == {"signal": "invalid_credentials"}


def test_business_membership_isolation_and_roles(client_and_session):
    client, TestingSession = client_and_session
    owner_token = register(client).json()["access_token"]
    created = client.post(
        "/api/v1/businesses",
        headers=auth_header(owner_token),
        json={"name": "Ahmed Restaurant", "slug": "ahmed-restaurant"},
    )
    assert created.status_code == 201
    business_id = created.json()["business"]["id"]
    assert created.json()["business"]["role"] == "owner"

    other_token = register(client, "sara@example.com").json()["access_token"]
    denied = client.get(f"/api/v1/businesses/{business_id}", headers=auth_header(other_token))
    assert denied.status_code == 404
    assert denied.json() == {"signal": "business_not_found"}

    # Sara becomes a member with a different role in the same business.
    with TestingSession() as db:
        sara = db.scalar(select(User).where(User.email == "sara@example.com"))
        db.add(Membership(business_id=business_id, user_id=sara.id, role=MembershipRole.MEMBER))
        db.commit()

    allowed = client.get(f"/api/v1/businesses/{business_id}", headers=auth_header(other_token))
    assert allowed.status_code == 200
    assert allowed.json()["business"]["role"] == "member"

    forbidden = client.patch(
        f"/api/v1/businesses/{business_id}",
        headers=auth_header(other_token),
        json={"name": "Hacked Name"},
    )
    assert forbidden.status_code == 403
    assert forbidden.json() == {"signal": "forbidden"}

    mine = client.get("/api/v1/businesses", headers=auth_header(owner_token))
    assert [b["slug"] for b in mine.json()["businesses"]] == ["ahmed-restaurant"]


def test_google_login_disabled_until_configured(client_and_session):
    client, _ = client_and_session
    response = client.post("/api/v1/auth/google", json={"id_token": "fake-token-value"})
    assert response.status_code == 503
    assert response.json() == {"signal": "google_login_not_configured"}
