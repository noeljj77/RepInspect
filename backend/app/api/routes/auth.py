import math

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_auth_limits, get_current_user
from app.core.config import get_settings
from app.core.rate_limit import AuthLimits, client_ip
from app.core.security import create_access_token, decode_token
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from app.services import sessions, users

router = APIRouter(prefix="/auth", tags=["auth"])

# Scoped to /api so the browser doesn't attach it to requests for the web app itself.
COOKIE_PATH = "/api"


def _set_session_cookie(response: Response, user: User) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=create_access_token(user.id),
        max_age=settings.access_token_expire_minutes * 60,
        path=COOKIE_PATH,
        httponly=True,  # not readable from JavaScript, so XSS can't steal the token
        secure=settings.cookie_secure,
        samesite="lax",  # not sent on cross-site POSTs, which blocks CSRF
    )


def _too_many(reason: str, wait_seconds: int) -> HTTPException:
    minutes = math.ceil(wait_seconds / 60)
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"{reason} Try again in {minutes} {'minute' if minutes == 1 else 'minutes'}.",
        headers={"Retry-After": str(wait_seconds)},
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    limits: AuthLimits = Depends(get_auth_limits),
) -> User:
    ip = client_ip(request, trust_proxy_headers=get_settings().trust_proxy_headers)
    if wait := limits.register_by_ip.retry_after(ip):
        raise _too_many("Too many new accounts from this network.", wait)
    limits.register_by_ip.record(ip)  # before the slow password hash, so a burst is counted

    try:
        user = users.create_user(
            db, email=body.email, display_name=body.display_name, password=body.password
        )
    except users.EmailAlreadyRegistered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None
    _set_session_cookie(response, user)
    return user


@router.post("/login", response_model=UserResponse)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    limits: AuthLimits = Depends(get_auth_limits),
) -> User:
    email = users.normalize_email(body.email)
    ip = client_ip(request, trust_proxy_headers=get_settings().trust_proxy_headers)

    wait = max(limits.login_by_email.retry_after(email), limits.login_by_ip.retry_after(ip))
    if wait:
        raise _too_many("Too many failed attempts.", wait)

    user = users.authenticate(db, email=email, password=body.password)
    if user is None:
        limits.login_by_email.record(email)
        limits.login_by_ip.record(ip)
        # One message for both "unknown email" and "wrong password".
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password"
        )
    # Only the email counter is cleared: otherwise an attacker could reset the per-IP
    # count by logging in to an account of their own between guesses.
    limits.login_by_email.reset(email)
    _set_session_cookie(response, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    claims = decode_token(token) if token else None
    if claims is not None:
        # Clearing the cookie only affects this browser; this makes a copied token useless too.
        sessions.revoke(db, claims)
    response.delete_cookie(
        key=settings.session_cookie_name,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> User:
    return user
