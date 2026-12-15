"""Password hashing (PBKDF2-SHA256) and signed login tokens (JWT, HS256)."""

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

import jwt

from app.core.config import get_settings

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 390_000
MIN_SECRET_LENGTH = 32  # HS256 needs a key of at least 256 bits


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def hash_password(password: str) -> str:
    """Hash with a random 16-byte salt; the result holds algorithm, iterations, salt and hash."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return f"{_ALGORITHM}${_ITERATIONS}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, hashed: str) -> bool:
    """True if the password matches; compares in constant time."""
    try:
        algorithm, iterations, salt, expected = hashed.split("$")
        if algorithm != _ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), base64.b64decode(salt), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(_b64(digest), expected)


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    role: str
    company_id: int


class TokenError(Exception):
    """The token is missing, malformed, badly signed or expired."""


def _secret() -> str:
    secret = get_settings().jwt_secret
    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(
            f"JWT_SECRET must be at least {MIN_SECRET_LENGTH} characters: put a long random "
            "value in .env")
    return secret


def create_token(claims: TokenClaims, now: datetime) -> str:
    """Signed token that expires JWT_EXPIRES_MINUTES after now."""
    expires = now + timedelta(minutes=get_settings().jwt_expires_minutes)
    payload = {
        "sub": str(claims.user_id),
        "role": claims.role,
        "company_id": claims.company_id,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def decode_token(token: str, now: datetime) -> TokenClaims:
    """Check signature and expiry against the given time; raise TokenError if not valid."""
    try:
        payload = jwt.decode(
            token, _secret(), algorithms=["HS256"],
            # Times are checked below against the app's clock, not the computer's clock.
            options={"verify_exp": False, "verify_iat": False, "verify_nbf": False,
                     "require": ["sub", "exp", "role", "company_id"]},
        )
        if int(payload["exp"]) <= int(now.timestamp()):
            raise TokenError("expired")
        return TokenClaims(int(payload["sub"]), str(payload["role"]), int(payload["company_id"]))
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise TokenError("invalid") from exc
