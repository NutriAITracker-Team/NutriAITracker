import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from app.core.config import settings
from app.core.errors import AppError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _create_token(user, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user) -> str:
    return _create_token(user, "access", timedelta(minutes=settings.access_token_minutes))


def create_refresh_token(user) -> str:
    return _create_token(user, "refresh", timedelta(days=settings.refresh_token_days))


def is_token_revoked(issued_at: int | None, valid_after: datetime | None) -> bool:
    if issued_at is None or valid_after is None:
        return False
    if valid_after.tzinfo is None:
        valid_after = valid_after.replace(tzinfo=timezone.utc)
    return int(issued_at) < int(valid_after.timestamp())


def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except ExpiredSignatureError as exc:
        raise AppError("TOKEN_EXPIRED", "Срок действия токена истёк", 401) from exc
    except InvalidTokenError as exc:
        raise AppError("TOKEN_INVALID", "Неверный токен", 401) from exc

    if payload.get("type") != expected_type:
        raise AppError("TOKEN_INVALID", "Неверный тип токена", 401)
    if not payload.get("sub"):
        raise AppError("TOKEN_INVALID", "В токене нет пользователя", 401)
    return payload
