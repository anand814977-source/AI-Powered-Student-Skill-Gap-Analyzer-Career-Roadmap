from datetime import datetime, timedelta, timezone
import bcrypt
from jose import jwt, JWTError
from app.core.config import get_settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def create_token(subject: str, *, minutes: int, purpose: str = "access", extra: dict | None = None) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    claims = {"sub": subject, "purpose": purpose, "iat": now, "exp": now + timedelta(minutes=minutes), **(extra or {})}
    return jwt.encode(claims, s.jwt_secret, algorithm=s.jwt_algorithm)


def decode_token(token: str, purpose: str = "access") -> dict:
    """Raises ValueError if invalid, expired, or issued for a different purpose."""
    s = get_settings()
    try:
        claims = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("invalid token") from exc
    if claims.get("purpose") != purpose:
        raise ValueError("wrong token purpose")
    return claims
