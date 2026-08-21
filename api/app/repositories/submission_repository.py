import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.submission import Submission


async def create(
    session: AsyncSession,
    *,
    widget_id: uuid.UUID,
    tenant_id: uuid.UUID,
    form_data: dict,
    ip_address: str,
    geo_country: str | None,
    geo_city: str | None,
) -> Submission:
    submission = Submission(
        widget_id=widget_id,
        tenant_id=tenant_id,
        form_data=form_data,
        ip_address=ip_address,
        geo_country=geo_country,
        geo_city=geo_city,
    )
    session.add(submission)
    # Flush, not commit, the caller owns the transaction boundary, the
    # same pattern every other repository in this codebase follows.
    await session.flush()
    return submission