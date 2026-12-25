from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.security import create_access_token
from app.auth.throttle import login_throttle
from app.models.db_models import User
from app.schemas.schemas import ChangePasswordIn, MeOut, TokenOut
from app.services import user_service
from app.services.audit_service import log_event
from app.storage.db import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/login", response_model=TokenOut)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 password flow (form-encoded `username` = email, `password`)."""
    ip = _client_ip(request)
    wait = login_throttle.retry_after(ip, form.username)
    if wait:
        log_event(db, actor=form.username.strip().lower() or "unknown", event_type="LOGIN_BLOCKED",
                  metadata={"ip": ip, "retry_after_seconds": wait})
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed sign-in attempts. Try again in {max(1, wait // 60)} minute(s).",
            headers={"Retry-After": str(wait)},
        )

    user = user_service.authenticate(db, form.username, form.password)
    if user is None:
        login_throttle.record_failure(ip, form.username)
        log_event(db, actor=form.username.strip().lower() or "unknown", event_type="LOGIN_FAILED", metadata={"ip": ip})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_throttle.reset(ip, form.username)
    user_service.mark_login(db, user)
    log_event(db, actor=user.email, event_type="LOGIN_SUCCESS", metadata={"ip": ip, "role": user.role})
    token, expires_in = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in,
            "user": user_service.me_to_dict(user)}


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user)):
    return user_service.me_to_dict(user)


@router.post("/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Tokens are stateless, so the client discards its token; this endpoint
    exists so the sign-out is recorded in the audit trail."""
    log_event(db, actor=user.email, event_type="LOGOUT", metadata={})
    return {"status": "logged_out"}


@router.post("/change-password")
def change_password(payload: ChangePasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        user_service.change_own_password(db, user, payload.current_password, payload.new_password)
    except user_service.UserError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "password_changed"}
