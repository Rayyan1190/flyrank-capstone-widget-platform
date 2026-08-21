import uuid
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.config import settings

# A single shared context so the hashing scheme is defined once, not
# re-picked at every call site.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(raw_password: str) -> str:
    return pwd_context.hash(raw_password)


def verify_password(raw_password: str, password_hash: str) -> bool:
    return pwd_context.verify(raw_password, password_hash)


def create_access_token(tenant_id: uuid.UUID) -> str:
    # The tenant id goes in "sub" since that is the standard JWT claim
    # for "who this token identifies", every protected route reads it
    # back out instead of trusting anything else in the request.
    expire_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_expire_minutes
    )
    payload = {"sub": str(tenant_id), "exp": expire_at}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> uuid.UUID:
    # Raises JWTError on expiry or tampering, the caller decides how to
    # turn that into an HTTP response, this function stays HTTP agnostic.
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    return uuid.UUID(payload["sub"])