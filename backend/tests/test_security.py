import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    is_token_revoked,
    verify_password,
)

user = SimpleNamespace(id=uuid.uuid4(), email="user@example.com", role="user")


def test_password_roundtrip():
    hashed = hash_password("Passw0rd!123")
    assert hashed != "Passw0rd!123"
    assert verify_password("Passw0rd!123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_access_token_decodes():
    payload = decode_token(create_access_token(user), "access")
    assert payload["sub"] == str(user.id)
    assert payload["type"] == "access"


def test_token_type_is_checked():
    with pytest.raises(AppError) as error:
        decode_token(create_refresh_token(user), "access")
    assert error.value.code == "TOKEN_INVALID"


def test_expired_token_is_rejected():
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {
            "sub": str(user.id),
            "type": "access",
            "iat": (now - timedelta(hours=2)).timestamp(),
            "exp": (now - timedelta(hours=1)).timestamp(),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(AppError) as error:
        decode_token(expired, "access")
    assert error.value.code == "TOKEN_EXPIRED"


def test_revocation_by_valid_after():
    issued = 1_700_000_000.0
    assert is_token_revoked(issued, datetime.fromtimestamp(issued + 10, timezone.utc))
    assert not is_token_revoked(issued, datetime.fromtimestamp(issued - 10, timezone.utc))
    assert not is_token_revoked(None, datetime.now(timezone.utc))
    assert not is_token_revoked(issued, None)


def test_token_issued_after_logout_is_valid():
    logged_out_at = datetime.now(timezone.utc)
    later = SimpleNamespace(id=user.id, email=user.email, role=user.role)
    token = create_access_token(later)
    payload = decode_token(token, "access")
    assert not is_token_revoked(payload["iat"], logged_out_at)
