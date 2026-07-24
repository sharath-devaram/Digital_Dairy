from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import client_ip, get_current_admin, login_rate_limiter
from app.models import Admin
from app.schemas import (
    AdminOut,
    ChangePasswordRequest,
    ChangeUsernameRequest,
    LoginRequest,
    TokenResponse,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    login_rate_limiter.check(ip)

    admin = db.query(Admin).filter(Admin.username == payload.username).first()

    # Constant-shape response whether username or password is wrong,
    # so we don't leak which one was incorrect.
    if admin is None or not verify_password(payload.password, admin.hashed_password):
        login_rate_limiter.record_failure(ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password")

    login_rate_limiter.record_success(ip)
    token = create_access_token(subject=admin.username)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=AdminOut)
def me(admin: Admin = Depends(get_current_admin)):
    return admin


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, admin.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Current password is incorrect")
    admin.hashed_password = hash_password(payload.new_password)
    db.commit()


@router.post("/change-username", status_code=status.HTTP_204_NO_CONTENT)
def change_username(
    payload: ChangeUsernameRequest,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, admin.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Current password is incorrect")

    exists = db.query(Admin).filter(Admin.username == payload.new_username).first()
    if exists and exists.id != admin.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")

    admin.username = payload.new_username
    db.commit()
