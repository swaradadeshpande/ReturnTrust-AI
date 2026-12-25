"""
Shared test fixtures.

The suite runs against a REAL database. Set TEST_DATABASE_URL to a PostgreSQL
URL (a throw-away database -- its tables are dropped and recreated for every
test):

    export TEST_DATABASE_URL=postgresql+psycopg://returntrust:returntrust@localhost:5432/returntrust_test

Without it, a temporary SQLite file is used so `pytest` still works anywhere.

The environment is configured BEFORE the app is imported, so the app's module
level engine points at the test database as well.
"""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="returntrust-tests-")
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_TMP}/test.db"

os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["SECRET_KEY"] = "test-secret-key-that-is-definitely-long-enough-0123456789"
os.environ["APP_ENV"] = "test"
os.environ.pop("ANTHROPIC_API_KEY", None)          # tests exercise the deterministic fallback
os.environ["ANTHROPIC_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth.throttle import login_throttle  # noqa: E402
from app.main import app  # noqa: E402
from app.models.db_models import Base, ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER  # noqa: E402
from app.storage.db import SessionLocal, engine, seed_reference_data  # noqa: E402

PASSWORD = "Test-Passw0rd!"
USERS = {
    ROLE_ADMIN: ("admin@test.local", "Test Admin"),
    ROLE_ANALYST: ("analyst@test.local", "Test Analyst"),
    ROLE_REVIEWER: ("reviewer@test.local", "Test Reviewer"),
}
IS_POSTGRES = engine.dialect.name == "postgresql"


def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture()
def db():
    """A clean database with reference data, plus a session on it."""
    from app.services import user_service

    reset_database()
    login_throttle.clear_all()
    session = SessionLocal()
    seed_reference_data(session)
    for role, (email, name) in USERS.items():
        user_service.create_user(session, email, name, PASSWORD, role, actor="test-setup")
    yield session
    session.close()


@pytest.fixture()
def client(db):
    return TestClient(app)


def _login(client, email, password=PASSWORD):
    return client.post("/api/auth/login", data={"username": email, "password": password})


@pytest.fixture()
def auth(client):
    """auth[ROLE] -> {'Authorization': 'Bearer ...'} obtained through the real login endpoint."""
    headers = {}
    for role, (email, _) in USERS.items():
        r = _login(client, email)
        assert r.status_code == 200, r.text
        headers[role] = {"Authorization": f"Bearer {r.json()['access_token']}"}
    return headers


HIGH_RISK_PAYLOAD = {
    "customer_id": "CUST-TEST-HIGH",
    "device_id": "DEV-TEST-0001",
    "account_age_days": 5, "city_tier": "Tier-1", "city": "Mumbai", "pincode": "411001",
    "payment_mode": "COD", "product_category": "Electronics", "order_value": 25000.0,
    "days_to_return": 0, "return_reason": "Wrong Item Received", "return_ratio_30d": 0.9,
    "cod_to_prepaid_ratio": 0.95, "device_id_user_count": 6, "category_risk_score": 0.9,
    "zip_code_fraud_rate": 0.5,
}
LOW_RISK_PAYLOAD = {
    "customer_id": "CUST-TEST-LOW",
    "account_age_days": 800, "city_tier": "Tier-2", "city": "Jaipur", "pincode": "302001",
    "payment_mode": "UPI", "product_category": "Home", "order_value": 900.0,
    "days_to_return": 10, "return_reason": "Defective Product", "return_ratio_30d": 0.1,
    "cod_to_prepaid_ratio": 0.2, "device_id_user_count": 1, "category_risk_score": 0.3,
    "zip_code_fraud_rate": 0.05,
}


@pytest.fixture()
def high_payload():
    return dict(HIGH_RISK_PAYLOAD)


@pytest.fixture()
def low_payload():
    return dict(LOW_RISK_PAYLOAD)
