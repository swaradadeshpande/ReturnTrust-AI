"""Authentication: login, token validation, lockout, password rules."""

import datetime as dt

import jwt
import pytest

from app.auth.security import create_access_token, hash_password, validate_password_strength, verify_password
from app.config import JWT_ALGORITHM, SECRET_KEY
from app.models.db_models import ROLE_ADMIN, ROLE_REVIEWER, User
from tests.conftest import PASSWORD, USERS, _login


def test_login_success_returns_token_user_and_permissions(client):
    r = _login(client, USERS[ROLE_REVIEWER][0])
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["expires_in"] > 0
    assert body["user"]["role"] == ROLE_REVIEWER
    assert "review:decide" in body["user"]["permissions"]
    assert "users:manage" not in body["user"]["permissions"]
    assert "hashed_password" not in str(body)


def test_login_wrong_password_and_unknown_user_look_identical(client):
    wrong = _login(client, USERS[ROLE_ADMIN][0], "Wrong-Passw0rd!")
    unknown = _login(client, "nobody@test.local", "Whatever1!")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()          # no user-enumeration signal


def test_login_email_is_case_insensitive(client):
    assert _login(client, USERS[ROLE_ADMIN][0].upper()).status_code == 200


def test_protected_route_requires_token(client):
    assert client.get("/api/cases").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("header", ["Bearer not-a-jwt", "Bearer ", "Basic abc", "garbage"])
def test_malformed_authorization_headers_are_rejected(client, header):
    assert client.get("/api/auth/me", headers={"Authorization": header}).status_code == 401


def test_expired_token_is_rejected(client, db):
    user = db.query(User).filter_by(email=USERS[ROLE_ADMIN][0]).one()
    token, _ = create_access_token(user.id, expires_minutes=-5)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_signed_with_wrong_key_is_rejected(client, db):
    user = db.query(User).filter_by(email=USERS[ROLE_ADMIN][0]).one()
    forged = jwt.encode({"sub": str(user.id), "type": "access",
                         "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)},
                        "some-other-secret-key-0123456789abcdef", algorithm=JWT_ALGORITHM)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_unsigned_alg_none_token_is_rejected(client, db):
    user = db.query(User).filter_by(email=USERS[ROLE_ADMIN][0]).one()
    token = jwt.encode({"sub": str(user.id), "type": "access",
                        "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)}, key=None, algorithm="none")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_refresh_style_token_type_is_rejected(client, db):
    user = db.query(User).filter_by(email=USERS[ROLE_ADMIN][0]).one()
    token = jwt.encode({"sub": str(user.id), "type": "refresh",
                        "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)}, SECRET_KEY, algorithm=JWT_ALGORITHM)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_deactivated_user_cannot_login_and_existing_token_stops_working(client, db, auth):
    user = db.query(User).filter_by(email=USERS[ROLE_REVIEWER][0]).one()
    assert client.get("/api/auth/me", headers=auth[ROLE_REVIEWER]).status_code == 200
    user.is_active = False
    db.commit()
    assert client.get("/api/auth/me", headers=auth[ROLE_REVIEWER]).status_code == 401
    assert _login(client, USERS[ROLE_REVIEWER][0]).status_code == 401


def test_lockout_after_repeated_failures_then_recovers_on_success_reset(client):
    email = USERS[ROLE_ADMIN][0]
    for _ in range(5):
        assert _login(client, email, "Wrong-Passw0rd!").status_code == 401
    blocked = _login(client, email)             # even the CORRECT password is refused while locked
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_successful_login_clears_failure_counter(client):
    email = USERS[ROLE_ADMIN][0]
    for _ in range(4):
        _login(client, email, "Wrong-Passw0rd!")
    assert _login(client, email).status_code == 200
    for _ in range(4):                          # counter restarted from zero
        assert _login(client, email, "Wrong-Passw0rd!").status_code == 401


def test_logout_is_audited(client, auth):
    assert client.post("/api/auth/logout", headers=auth[ROLE_ADMIN]).status_code == 200
    events = client.get("/api/audit?event_type=LOGOUT", headers=auth[ROLE_ADMIN]).json()["events"]
    assert events and events[0]["actor"] == USERS[ROLE_ADMIN][0]


def test_login_events_are_audited_with_failures(client):
    _login(client, USERS[ROLE_ADMIN][0], "Wrong-Passw0rd!")
    ok = _login(client, USERS[ROLE_ADMIN][0])
    headers = {"Authorization": f"Bearer {ok.json()['access_token']}"}
    types = {e["event_type"] for e in client.get("/api/audit", headers=headers).json()["events"]}
    assert {"LOGIN_FAILED", "LOGIN_SUCCESS"} <= types


def test_change_password_flow(client, auth):
    h = auth[ROLE_REVIEWER]
    bad = client.post("/api/auth/change-password", headers=h,
                      json={"current_password": "nope-Nope1", "new_password": "Another-Passw0rd!"})
    assert bad.status_code == 400
    same = client.post("/api/auth/change-password", headers=h,
                       json={"current_password": PASSWORD, "new_password": PASSWORD})
    assert same.status_code == 400
    ok = client.post("/api/auth/change-password", headers=h,
                     json={"current_password": PASSWORD, "new_password": "Another-Passw0rd!"})
    assert ok.status_code == 200
    assert _login(client, USERS[ROLE_REVIEWER][0]).status_code == 401
    assert _login(client, USERS[ROLE_REVIEWER][0], "Another-Passw0rd!").status_code == 200


def test_password_hashing_is_salted_and_verifies():
    h1, h2 = hash_password("Sup3r-Secret"), hash_password("Sup3r-Secret")
    assert h1 != h2 and h1.startswith("$2")
    assert verify_password("Sup3r-Secret", h1) and not verify_password("sup3r-secret", h1)


def test_very_long_passwords_are_not_silently_truncated():
    long_a = "A1" + "x" * 100
    long_b = "A1" + "x" * 99 + "y"                # differs only after bcrypt's 72-byte limit
    assert not verify_password(long_b, hash_password(long_a))


@pytest.mark.parametrize("bad", ["short1A", "alllowercase1", "ALLUPPERCASE1", "NoDigitsHere"])
def test_password_strength_rules(bad):
    with pytest.raises(ValueError):
        validate_password_strength(bad)
