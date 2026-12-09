"""Password hashing using stdlib PBKDF2-HMAC-SHA256.

Deliberately dependency-free (no bcrypt/argon2 install): per-user random salt
plus a high iteration count is adequate for this project and keeps the
local-first build lean. The stored value is self-describing:

    pbkdf2_sha256$<iterations>$<salt_b64>$<hash_b64>
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 210_000
_SALT_BYTES = 16


def _b64encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _b64decode(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))


def hash_password(password: str, iterations: int = _ITERATIONS) -> str:
    """Hash a plaintext password into a self-describing stored string."""
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return f"{_ALGORITHM}${iterations}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, stored: str) -> bool:
    """Validate a plaintext password against a stored hash string.

    Constant-time comparison on the derived digest to avoid timing leaks.
    Returns False for malformed stored values instead of raising.
    """
    try:
        algorithm, iterations_text, salt_text, hash_text = stored.split("$", 3)
        if algorithm != _ALGORITHM:
            return False
        iterations = int(iterations_text)
        salt = _b64decode(salt_text)
        expected = _b64decode(hash_text)
    except (ValueError, TypeError):
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(digest, expected)


def random_hex_password(length: int = 16) -> str:
    """Cryptographically random password (used for bootstrap generation)."""
    return secrets.token_hex(length)