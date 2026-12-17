"""Fixed scrypt parameters; never accept work factors supplied by a client."""
import hashlib
import hmac
import re
import secrets


def normalize_username(value: str) -> str:
    name = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", name):
        raise ValueError("Login: 3–64 znaki a-z, cyfry, kropka, myślnik i podkreślenie.")
    return name


def password_bytes(value: str) -> bytes:
    raw = value.encode("utf-8")
    if not 15 <= len(value) <= 128 or len(raw) > 512 or "\x00" in value:
        raise ValueError("Hasło musi mieć 15–128 znaków.")
    return raw


def derive(raw: bytes, salt: bytes) -> bytes:
    return hashlib.scrypt(raw, salt=salt, n=131072, r=8, p=1, maxmem=268435456, dklen=32)


def hash_password(value: str) -> str:
    raw = password_bytes(value)
    salt = secrets.token_bytes(16)
    return "scrypt-v1$" + salt.hex() + "$" + derive(raw, salt).hex()


def verify_password(value: str, encoded: str) -> bool:
    # A nonexistent account incurs the same expensive work as an existing one.
    match = re.fullmatch(r"scrypt-v1\$([a-f0-9]{32})\$([a-f0-9]{64})", encoded)
    salt = bytes.fromhex(match[1]) if match else b"\x00" * 16
    expected = bytes.fromhex(match[2]) if match else b"\x00" * 32
    try:
        raw = password_bytes(value)
    except ValueError:
        raw = b"invalid-password"
    actual = derive(raw, salt)
    return hmac.compare_digest(actual, expected) and match is not None
