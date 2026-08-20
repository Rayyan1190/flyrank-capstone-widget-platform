import uuid
from datetime import datetime

from sqlalchemy import String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Tenant(Base):
    __tablename__ = "tenants"

    # This id is the same value every other table calls tenant_id, kept
    # as one column instead of a separate user table since one tenant
    # always maps to exactly one login for this capstone's scope.
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Unique at the database level so a duplicate signup can never slip
    # through, even if two requests race each other.
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    # Sized for a bcrypt hash, the raw password never reaches this column.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )