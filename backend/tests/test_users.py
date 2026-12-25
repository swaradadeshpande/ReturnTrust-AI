"""User management business rules."""

from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER, User
from tests.conftest import USERS, _login

A, N, R = ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER
NEW = {"email": "New.Person@Test.Local", "full_name": "New Person", "password": "Valid-Passw0rd!", "role": R}


def test_create_user_normalises_email_hashes_password_and_audits(client, auth, db):
    r = client.post("/api/users", json=NEW, headers=auth[A])
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new.person@test.local" and body["role"] == R
    assert "password" not in str(body).lower().replace("password_reset", "")
    stored = db.query(User).filter_by(email="new.person@test.local").one()
    assert stored.hashed_password != NEW["password"] and stored.hashed_password.startswith("$2")
    assert _login(client, "new.person@test.local", NEW["password"]).status_code == 200
    audit = client.get("/api/audit?event_type=USER_CREATED", headers=auth[A]).json()["events"]
    assert any(e["metadata"].get("email") == "new.person@test.local" for e in audit)


def test_duplicate_email_is_409(client, auth):
    assert client.post("/api/users", json=NEW, headers=auth[A]).status_code == 201
    assert client.post("/api/users", json=NEW, headers=auth[A]).status_code == 409


def test_weak_password_and_bad_role_are_400(client, auth):
    assert client.post("/api/users", json={**NEW, "password": "weak"}, headers=auth[A]).status_code == 400
    assert client.post("/api/users", json={**NEW, "role": "SUPERUSER"}, headers=auth[A]).status_code == 400


def test_invalid_email_is_422(client, auth):
    assert client.post("/api/users", json={**NEW, "email": "not-an-email"}, headers=auth[A]).status_code == 422


def _uid(client, auth, role):
    users = client.get("/api/users", headers=auth[A]).json()
    return next(u["id"] for u in users if u["email"] == USERS[role][0])


def test_admin_cannot_deactivate_or_demote_self(client, auth):
    me = _uid(client, auth, A)
    assert client.patch(f"/api/users/{me}", json={"is_active": False}, headers=auth[A]).status_code == 400
    assert client.patch(f"/api/users/{me}", json={"role": R}, headers=auth[A]).status_code == 400


def test_last_active_admin_is_protected(client, auth):
    other = client.post("/api/users", json={**NEW, "email": "second.admin@test.local", "role": A}, headers=auth[A]).json()
    # with two admins, the first may be demoted by the second...
    second_login = _login(client, "second.admin@test.local", NEW["password"]).json()
    second = {"Authorization": f"Bearer {second_login['access_token']}"}
    first_id = _uid(client, auth, A)
    assert client.patch(f"/api/users/{first_id}", json={"role": R}, headers=second).status_code == 200
    # ...but now `second` is the only admin and cannot be removed by anyone
    assert client.patch(f"/api/users/{other['id']}", json={"is_active": False}, headers=second).status_code == 400


def test_role_change_takes_effect_immediately(client, auth):
    rid = _uid(client, auth, R)
    assert client.get("/api/audit", headers=auth[R]).status_code == 403
    assert client.patch(f"/api/users/{rid}", json={"role": N}, headers=auth[A]).status_code == 200
    assert client.get("/api/audit", headers=auth[R]).status_code == 200   # same token, new role


def test_admin_reset_password(client, auth):
    rid = _uid(client, auth, R)
    assert client.post(f"/api/users/{rid}/reset-password", json={"new_password": "weak"}, headers=auth[A]).status_code == 400
    assert client.post(f"/api/users/{rid}/reset-password", json={"new_password": "Reset-Passw0rd!"}, headers=auth[A]).status_code == 200
    assert _login(client, USERS[R][0]).status_code == 401
    assert _login(client, USERS[R][0], "Reset-Passw0rd!").status_code == 200


def test_update_unknown_user_is_404(client, auth):
    assert client.patch("/api/users/99999", json={"full_name": "x"}, headers=auth[A]).status_code == 404
