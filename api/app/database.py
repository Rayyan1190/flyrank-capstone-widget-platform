from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# One shared engine for the whole process, pooling connections instead of
# opening a fresh one per request.
engine = create_async_engine(settings.database_url, echo=False)

# Sessions are created per request through this factory, never reused
# across requests, so one failed transaction can never leak into another.
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    # Every ORM model inherits from this so Alembic can discover all
    # tables from a single metadata object.
    pass