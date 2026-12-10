import hashlib
import secrets

from fastapi import Header, HTTPException, Request, status
import jwt

from app.config import settings


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, salt, expected = password_hash.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
        return secrets.compare_digest(actual, expected)
    except (TypeError, ValueError):
        return False


def require_auth(
    request: Request,
    x_api_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> dict:
    if settings.auth_disabled:
        return {"role": "admin", "sub": "development"}

    if x_api_key and x_api_key == settings.auth_api_key:
        return {"role": "api_client", "sub": "api-key"}

    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:].strip()
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            role = payload.get("role")
            if role not in {"admin", "technical_lead", "technician", "api_client"}:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role khong duoc phep truy cap")
            return payload
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token khong hop le") from exc

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Chua dang nhap hoac API key khong hop le")
