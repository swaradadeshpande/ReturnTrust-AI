"""
dependencies.py
---------------
FastAPI dependencies: resolve the current user from the Bearer token (always
re-reading the user row, so deactivation and role changes take effect
immediately) and enforce a permission.
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.permissions import ALL_PERMISSIONS, has_permission
from app.auth.security import decode_access_token
from app.models.db_models import User
from app.storage.db import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

_CREDENTIALS_EXC = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, ValueError):
        raise _CREDENTIALS_EXC
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _CREDENTIALS_EXC
    return user


def require_permission(permission: str):
    """Dependency factory: `Depends(require_permission("cases:read"))`.
    Returns the authenticated user so handlers can use it as the audit actor."""
    if permission not in ALL_PERMISSIONS:
        raise ValueError(f"unknown permission: {permission}")

    def checker(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your role ({user.role}) does not have permission '{permission}'.",
            )
        return user

    return checker
