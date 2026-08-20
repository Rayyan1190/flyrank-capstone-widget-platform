import uuid
import enum
from datetime import datetime

from sqlalchemy import String, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SubmissionStatus(str, enum.Enum):
    # Spam rows are kept, not deleted, so a caught bot submission still
    # shows up as proof during the demo without polluting real stats.
    VALID = "valid"
    SPAM = "spam"


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    widget_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("widgets.id"), nullable=False
    )

    # Stored directly here, not only reachable through widget_id, so
    # dashboard queries can filter by tenant without an extra join.
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )

    form_data: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Sized for the longest possible IPv6 string representation.
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)

    # Null exactly when both geo providers failed, the enrichment chain
    # is expected to degrade to this rather than raise.
    geo_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    geo_city: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[SubmissionStatus] = mapped_column(
        nullable=False, default=SubmissionStatus.VALID
    )

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )

    __table_args__ = (
        # Backs the dashboard's per-widget-over-time queries, which
        # always filter on this exact pair of columns.
        Index("ix_submissions_widget_id_created_at", "widget_id", "created_at"),
    )