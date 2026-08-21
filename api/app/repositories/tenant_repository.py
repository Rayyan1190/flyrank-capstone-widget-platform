import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant


async def get_by_email(session: AsyncSession, email: str) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.email == email))
    return result.scalar_one_or_none()


async def get_by_id(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    return await session.get(Tenant, tenant_id)


async def create(session: AsyncSession, email: str, password_hash: str) -> Tenant:
    tenant = Tenant(email=email, password_hash=password_hash)
    session.add(tenant)
    # Flush, not commit, so the caller (the service) still owns the
    # transaction boundary and can roll back if something after this fails.
    await session.flush()
    return tenant