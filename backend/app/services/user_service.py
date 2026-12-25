"""
user_service.py
---------------
User management + authentication business logic. Routes stay thin; every
state-changing operation writes an audit event with the acting user's email.
"""

import datetime as dt

from sqlalchemy.orm import Session

from app.auth.permissions import ROLE_LABELS, permissions_for
from app.auth.security import (
    DUMMY_HASH, hash_password, validate_password_strength, verify_password,
)
from app.models.db_models import ALL_ROLES, ROLE_ADMIN, User
from app.services.audit_service import log_event


class UserError(ValueError):
    """A user-presentable validation/business-rule failure (HTTP 400)."""


class UserNotFound(LookupError):
    pass


class EmailTaken(UserError):
    pass


def _iso(value):
    return value.isoformat() if value else None


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "role_label": ROLE_LABELS.get(user.role, user.role),
        "is_active": bool(user.is_active),
        "created_at": _iso(user.created_at),
        "last_login_at": _iso(user.last_login_at),
    }


def me_to_dict(user: User) -> dict:
    return {**user_to_dict(user), "permissions": permissions_for(user.role)}


def get_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.strip().lower()).first()


def authenticate(db: Session, email: str, password: str) -> User | None:
    """Constant-ish time: always runs one bcrypt verification."""
    user = get_by_email(db, email)
    if user is None:
        verify_password(password, DUMMY_HASH)
        return None
    ok = verify_password(password, user.hashed_password)
    if not ok or not user.is_active:
        return None
    return user


def mark_login(db: Session, user: User) -> None:
    user.last_login_at = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    db.add(user)
    db.commit()


def _check_role(role: str) -> None:
    if role not in ALL_ROLES:
        raise UserError(f"Invalid role '{role}'. Choose one of: {', '.join(ALL_ROLES)}.")


def _check_password(password: str) -> None:
    try:
        validate_password_strength(password)
    except ValueError as e:
        raise UserError(str(e))


def create_user(db: Session, email: str, full_name: str, password: str, role: str, actor: str = "system") -> User:
    _check_role(role)
    _check_password(password)
    email = email.strip().lower()
    if get_by_email(db, email):
        raise EmailTaken("A user with this email already exists.")
    user = User(email=email, full_name=full_name.strip(), hashed_password=hash_password(password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    log_event(db, actor=actor, event_type="USER_CREATED", metadata={"user_id": user.id, "email": user.email, "role": role})
    return user


def list_users(db: Session) -> list[User]:
    return db.query(User).order_by(User.created_at.asc(), User.id.asc()).all()


def _active_admin_count(db: Session) -> int:
    return db.query(User).filter(User.role == ROLE_ADMIN, User.is_active.is_(True)).count()


def update_user(db: Session, user_id: int, actor_user: User, full_name=None, role=None, is_active=None) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFound(f"user {user_id} not found")

    changes = {}
    if role is not None and role != user.role:
        _check_role(role)
        if user.id == actor_user.id:
            raise UserError("You cannot change your own role.")
        if user.role == ROLE_ADMIN and user.is_active and _active_admin_count(db) <= 1:
            raise UserError("At least one active administrator must remain.")
        changes["role"] = {"from": user.role, "to": role}
        user.role = role

    if is_active is not None and is_active != user.is_active:
        if user.id == actor_user.id and not is_active:
            raise UserError("You cannot deactivate your own account.")
        if (not is_active) and user.role == ROLE_ADMIN and _active_admin_count(db) <= 1:
            raise UserError("At least one active administrator must remain.")
        changes["is_active"] = {"from": user.is_active, "to": is_active}
        user.is_active = is_active

    if full_name is not None and full_name.strip() and full_name.strip() != user.full_name:
        changes["full_name"] = {"from": user.full_name, "to": full_name.strip()}
        user.full_name = full_name.strip()

    if changes:
        db.add(user)
        db.commit()
        db.refresh(user)
        log_event(db, actor=actor_user.email, event_type="USER_UPDATED",
                  metadata={"user_id": user.id, "email": user.email, "changes": changes})
    return user


def reset_password(db: Session, user_id: int, new_password: str, actor_user: User) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFound(f"user {user_id} not found")
    _check_password(new_password)
    user.hashed_password = hash_password(new_password)
    db.add(user)
    db.commit()
    log_event(db, actor=actor_user.email, event_type="PASSWORD_RESET",
              metadata={"user_id": user.id, "email": user.email})
    return user


def change_own_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.hashed_password):
        raise UserError("Current password is incorrect.")
    _check_password(new_password)
    if verify_password(new_password, user.hashed_password):
        raise UserError("New password must be different from the current one.")
    user.hashed_password = hash_password(new_password)
    db.add(user)
    db.commit()
    log_event(db, actor=user.email, event_type="PASSWORD_CHANGED", metadata={"user_id": user.id})
