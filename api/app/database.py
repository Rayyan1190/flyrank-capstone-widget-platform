from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.config import settings

# NullPool means every checkout opens a fresh asyncpg connection and
# closes it right after, instead of keeping one alive in a pool. A
# pooled connection stays tied to the event loop that created it, and
# pytest-asyncio starts a new loop per test, so a reused connection
# from an earlier test crashes with a cross loop error. At this
# capstone's traffic, the extra connect cost is not worth chasing loop
# lifetimes to avoid.
engine = create_async_engine(settings.database_url, echo=False, poolclass=NullPool)

# Sessions are created per request through this factory, never reused
# across requests, so one failed transaction can never leak into another.
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    # Every ORM model inherits from this so Alembic can discover all
    # tables from a single metadata object.
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    # A fresh session per request, closed automatically once the route
    # handler finishes, so nothing ever holds a connection open by accident.
    async with AsyncSessionLocal() as session:
        yield session