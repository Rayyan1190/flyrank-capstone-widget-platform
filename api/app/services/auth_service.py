from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import tenant_repository


async def signup(session: AsyncSession, email: str, password: str) -> str:
    # Checked before insert instead of relying only on the unique
    # constraint, so the caller gets a clear domain error instead of a
    # raw database integrity error.
    existing = await tenant_repository.get_by_email(session, email)
    if existing is not None:
        raise EmailAlreadyRegisteredError()

    tenant = await tenant_repository.create(session, email, hash_password(password))
    await session.commit()
    return create_access_token(tenant.id)


async def login(session: AsyncSession, email: str, password: str) -> str:
    tenant = await tenant_repository.get_by_email(session, email)

    # Same error for "no such email" and "wrong password" on purpose,
    # so a caller can never use this endpoint to discover which emails
    # are registered.
    if tenant is None or not verify_password(password, tenant.password_hash):
        raise InvalidCredentialsError()

    return create_access_token(tenant.id)