from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from db.session import get_db
from helpers.logging_config import get_logger, user_id_var

logger = get_logger("security")
from helpers.config import get_settings
from models import ResponseSignal
from modules.identity import User

password_hasher = PasswordHasher()  # Argon2id by default
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_access_token(user: User) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def unauthorized():
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"signal": ResponseSignal.UNAUTHORIZED.value},
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Return the authenticated User. Identity comes only from verified JWT sub."""
    if credentials is None:
        unauthorized()
    settings = get_settings()
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError:
        logger.warning("invalid_access_token", extra={"security": True, "status": 401})
        unauthorized()
    if payload.get("type") != "access" or not payload.get("sub"):
        unauthorized()
    user = db.get(User, payload["sub"])
    if user is None or not user.is_active:
        unauthorized()
    request.state.user_id = user.id
    user_id_var.set(user.id)
    return user


def get_optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Return the user when a valid token is present, otherwise None (guest)."""
    if credentials is None:
        return None
    return get_current_user(request=request, credentials=credentials, db=db)
