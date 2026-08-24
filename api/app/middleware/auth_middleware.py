import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError

from app.core.security import decode_access_token

# auto_error=False so a missing header does not short circuit with
# FastAPI's default 403, that code means authenticated but not
# permitted, a missing token means never authenticated at all, which
# is 401. Handled explicitly below instead.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_tenant_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> uuid.UUID:
    # A single choke point every owner route depends on, so no route
    # can accidentally skip authentication or read the token differently.
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    try:
        return decode_access_token(credentials.credentials)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )