import hashlib
import hmac
import os
import uuid

import jwt

from app.config import settings
from app.errors import AppError


PASSWORD_HASH_ALGORITHM = "sha256"
PASSWORD_HASH_ITERATIONS = 100000
PASSWORD_SALT_BYTES = 16


def create_access_token(user_id: uuid.UUID, role: str) -> str:
    payload = {
        "user_id": str(user_id),
        "role": role,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    if salt_hex is None:
        salt = os.urandom(PASSWORD_SALT_BYTES)
    else:
        salt = bytes.fromhex(salt_hex)

    password_hash = hashlib.pbkdf2_hmac(
        PASSWORD_HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )

    return password_hash.hex(), salt.hex()


def verify_password(password: str, password_hash: str | None, password_salt: str | None) -> bool:
    if not password_hash or not password_salt:
        return False

    try:
        expected_hash = bytes.fromhex(password_hash)
        actual_hash, _ = hash_password(password, password_salt)
    except ValueError:
        return False

    return hmac.compare_digest(actual_hash, expected_hash.hex())


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    if "user_id" not in payload or "role" not in payload:
        raise AppError(401, "UNAUTHORIZED", "invalid or missing token")

    return payload
