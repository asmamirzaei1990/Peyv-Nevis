
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.models import User


ALGORITHM = "HS256"

security_scheme = HTTPBearer()


def _ensure_secret_key():
    key = settings.secret_key.strip()

    if len(key) < 32 or key.upper().startswith("CHANGE"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="کلید امنیتی تنظیم نشده است. مقدار SECRET_KEY را در فایل .env به یک رشته تصادفی حداقل ۳۲ کاراکتری تغییر دهید.",
        )


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")

    if len(encoded) > 72:
        raise ValueError("رمز عبور نباید بیشتر از ۷۲ بایت باشد.")

    return bcrypt.hashpw(
        encoded,
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        encoded = password.encode("utf-8")

        if len(encoded) > 72:
            return False

        return bcrypt.checkpw(
            encoded,
            hashed.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int) -> str:
    _ensure_secret_key()

    expire = datetime.now(timezone.utc) + timedelta(hours=24)

    return jwt.encode(
        {
            "sub": str(user_id),
            "exp": expire,
        },
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    _ensure_secret_key()

    try:
        token = credentials.credentials

        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
        )

        user_id = int(payload.get("sub", ""))

    except (JWTError, ValueError, TypeError):
        raise unauthorized

    user = db.get(User, user_id)

    if not user:
        raise unauthorized

    return user
