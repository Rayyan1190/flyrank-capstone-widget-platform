import uuid
import enum
from datetime import datetime

from sqlalchemy import String, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class WidgetType(str, enum.Enum):
    # Kept as only two values on purpose, the manual warns against
    # building a full form builder for this capstone.
    SIGNUP = "signup"
    CTA_POPOVER = "cta_popover"


class Widget(Base):
    __tablename__ = "widgets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Indexed because every owner query and every submission write
    # filters by this column, it is the tenant isolation boundary.
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )

    type: Mapped[WidgetType] = mapped_column(nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # Optional, purely descriptive text for the owner, never shown to visitors.
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # JSONB so the shape can differ per widget type without a schema
    # migration, while still staying queryable inside Postgres.
    form_fields: Mapped[dict] = mapped_column(JSONB, nullable=False)

    button_text: Mapped[str] = mapped_column(
        String(100), nullable=False, default="Submit"
    )

    display_options: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Bumped on every edit so the embed script URL can change and
    # browsers are forced to fetch the new version instead of a stale cache.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )