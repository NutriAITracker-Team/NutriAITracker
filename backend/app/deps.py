import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import decode_token, is_token_revoked
from app.db import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise AppError("TOKEN_INVALID", "Требуется авторизация", 401)

    payload = decode_token(credentials.credentials, "access")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, TypeError) as exc:
        raise AppError("TOKEN_INVALID", "Неверный токен", 401) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("TOKEN_INVALID", "Пользователь не найден или отключён", 401)
    if is_token_revoked(payload.get("iat"), user.tokens_valid_after):
        raise AppError("TOKEN_INVALID", "Сессия завершена, войдите заново", 401)
    return user


def get_client_ip(request: Request) -> str | None:
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
    if request.client is not None:
        return request.client.host[:45]
    return None
