import httpx
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db.session import get_db
from helpers.logging_config import get_logger

logger = get_logger("auth")
from helpers.config import get_settings
from models import ResponseSignal
from modules import rate_limit
from modules.identity import User
from modules.schemas import GoogleLoginRequest, LoginRequest, RegisterRequest
from modules.security import create_access_token, get_current_user, hash_password, verify_password

auth_router = APIRouter(prefix="/api/v1/auth", tags=["api_v1", "auth"])


def user_payload(user: User):
    return {"id": user.id, "email": user.email, "display_name": user.display_name}


def token_response(signal: ResponseSignal, user: User, status_code: int):
    return JSONResponse(
        status_code=status_code,
        content={
            "signal": signal.value,
            "access_token": create_access_token(user),
            "token_type": "bearer",
            "user": user_payload(user),
        },
    )


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def rate_limited_response():
    return JSONResponse(status_code=status.HTTP_429_TOO_MANY_REQUESTS, content={"signal": ResponseSignal.RATE_LIMITED.value})


@auth_router.post("/register")
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    ip_key = f"register:ip:{client_ip(request)}"
    if rate_limit.is_limited(ip_key, 5, 3600):
        return rate_limited_response()
    rate_limit.record(ip_key, 3600)
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"signal": ResponseSignal.USER_ALREADY_EXISTS.value},
        )
    user = User(
        email=payload.email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        logger.warning("registration_duplicate_race")
        db.rollback()
        return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"signal": ResponseSignal.USER_ALREADY_EXISTS.value})
    db.refresh(user)
    return token_response(ResponseSignal.USER_REGISTERED, user, status.HTTP_201_CREATED)


@auth_router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_key = f"login:email:{payload.email}"
    ip_key = f"login:ip:{client_ip(request)}"
    if rate_limit.is_limited(email_key, 5, 900) or rate_limit.is_limited(ip_key, 10, 900):
        return rate_limited_response()
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        rate_limit.record(email_key, 900)
        rate_limit.record(ip_key, 900)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"signal": ResponseSignal.INVALID_CREDENTIALS.value},
        )
    rate_limit.clear(email_key)
    return token_response(ResponseSignal.LOGIN_SUCCESS, user, status.HTTP_200_OK)


@auth_router.post("/google")
def google_login(payload: GoogleLoginRequest, db: Session = Depends(get_db)):
    """Verify a Google ID token server-side. Disabled until GOOGLE_CLIENT_ID is set."""
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"signal": ResponseSignal.GOOGLE_LOGIN_NOT_CONFIGURED.value},
        )
    try:
        response = httpx.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": payload.id_token},
            timeout=10,
        )
        response.raise_for_status()
        claims = response.json()
    except Exception:
        logger.exception("google_login_verification_failed")
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"signal": ResponseSignal.GOOGLE_LOGIN_FAILED.value},
        )
    email = str(claims.get("email", "")).lower()
    if (
        claims.get("aud") != settings.GOOGLE_CLIENT_ID
        or str(claims.get("email_verified")).lower() != "true"
        or not claims.get("sub")
        or not email
    ):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"signal": ResponseSignal.GOOGLE_LOGIN_FAILED.value},
        )
    user = db.scalar(select(User).where(User.google_sub == claims["sub"]))
    if user is None:
        user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, display_name=claims.get("name") or email.split("@")[0], google_sub=claims["sub"])
        db.add(user)
    elif not user.google_sub:
        user.google_sub = claims["sub"]
    db.commit()
    db.refresh(user)
    return token_response(ResponseSignal.LOGIN_SUCCESS, user, status.HTTP_200_OK)


@auth_router.get("/me")
def me(current_user=Depends(get_current_user)):
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"signal": ResponseSignal.CURRENT_USER.value, "user": user_payload(current_user)},
    )
