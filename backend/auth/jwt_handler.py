"""
auth/jwt_handler.py
--------------------
Handles creating and decoding JWT (JSON Web Tokens).

A JWT is just a signed piece of text that encodes some data (like
user_name and role) plus an expiry time. The server can verify it
wasn't tampered with using JWT_SECRET, without needing to hit the
database on every single request.
"""

from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from backend.config import settings


def create_access_token(data: dict) -> str:
    """
    Create a signed JWT containing the given data (e.g. user_name, role),
    plus an expiry timestamp.

    Example call:
        token = create_access_token({"sub": user.user_name, "role": user.role.value})
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> dict | None:
    """
    Decode and verify a JWT. Returns the payload dict if valid,
    or None if the token is invalid/expired/tampered with.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        return None