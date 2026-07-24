import datetime as dt
from collections import defaultdict

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Admin
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_admin(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")

    payload = decode_access_token(creds.credentials)
    if payload is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    admin = db.query(Admin).filter(Admin.username == payload.get("sub")).first()
    if admin is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Admin no longer exists")

    return admin


def get_optional_admin(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Admin | None:
    """Used on public read endpoints that behave differently for the admin
    (e.g. seeing unpublished drafts). Never raises."""
    if creds is None:
        return None
    payload = decode_access_token(creds.credentials)
    if payload is None:
        return None
    return db.query(Admin).filter(Admin.username == payload.get("sub")).first()


def client_ip(request: Request) -> str:
    # Respect a reverse proxy (nginx/caddy) if X-Forwarded-For is set.
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class _LoginRateLimiter:
    """
    Simple in-memory lockout for the login endpoint: N failed attempts per IP
    within a window triggers a temporary lockout. In-memory is fine for a
    single-instance/single-admin deployment; swap for Redis if you ever scale out.
    """

    def __init__(self):
        self._attempts: dict[str, list[dt.datetime]] = defaultdict(list)

    def check(self, ip: str):
        window_start = dt.datetime.now(dt.timezone.utc) - dt.timedelta(
            minutes=settings.LOGIN_LOCKOUT_MINUTES
        )
        self._attempts[ip] = [t for t in self._attempts[ip] if t > window_start]
        if len(self._attempts[ip]) >= settings.LOGIN_MAX_ATTEMPTS:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Too many failed login attempts. Try again in "
                f"{settings.LOGIN_LOCKOUT_MINUTES} minutes.",
            )

    def record_failure(self, ip: str):
        self._attempts[ip].append(dt.datetime.now(dt.timezone.utc))

    def record_success(self, ip: str):
        self._attempts.pop(ip, None)


login_rate_limiter = _LoginRateLimiter()
