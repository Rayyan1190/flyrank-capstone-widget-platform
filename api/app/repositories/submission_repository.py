import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.submission import Submission, SubmissionStatus
from app.models.widget import Widget


async def create(
    session: AsyncSession,
    *,
    widget_id: uuid.UUID,
    tenant_id: uuid.UUID,
    form_data: dict,
    ip_address: str,
    geo_country: str | None,
    geo_city: str | None,
    # Defaults to valid so every existing caller (the real submission
    # flow) is unaffected, only the seed script ever passes spam explicitly.
    status: SubmissionStatus = SubmissionStatus.VALID,
    idempotency_key: str | None = None,
) -> Submission:
    submission = Submission(
        widget_id=widget_id,
        tenant_id=tenant_id,
        form_data=form_data,
        ip_address=ip_address,
        geo_country=geo_country,
        geo_city=geo_city,
        status=status,
        idempotency_key=idempotency_key,
    )
    session.add(submission)
    # Flush, not commit, the caller owns the transaction boundary, the
    # same pattern every other repository in this codebase follows.
    await session.flush()
    return submission


async def get_by_widget_and_idempotency_key(
    session: AsyncSession, widget_id: uuid.UUID, idempotency_key: str
) -> Submission | None:
    result = await session.execute(
        select(Submission).where(
            Submission.widget_id == widget_id,
            Submission.idempotency_key == idempotency_key,
        )
    )
    return result.scalar_one_or_none()


async def list_by_tenant(
    session: AsyncSession, tenant_id: uuid.UUID, limit: int, offset: int
) -> list[Submission]:
    result = await session.execute(
        select(Submission)
        .where(Submission.tenant_id == tenant_id)
        .order_by(Submission.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_by_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    result = await session.execute(
        select(func.count()).select_from(Submission).where(Submission.tenant_id == tenant_id)
    )
    return result.scalar_one()


async def count_by_tenant_and_status(
    session: AsyncSession, tenant_id: uuid.UUID, status: SubmissionStatus
) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Submission)
        .where(Submission.tenant_id == tenant_id, Submission.status == status)
    )
    return result.scalar_one()


async def stats_by_widget(session: AsyncSession, tenant_id: uuid.UUID) -> list[tuple]:
    # Only rows with at least one valid submission show up, an empty
    # widget adds nothing worth showing on a stats page.
    result = await session.execute(
        select(Widget.id, Widget.title, func.count(Submission.id))
        .join(Submission, Submission.widget_id == Widget.id)
        .where(
            Submission.tenant_id == tenant_id,
            Submission.status == SubmissionStatus.VALID,
        )
        .group_by(Widget.id, Widget.title)
    )
    return result.all()


async def stats_by_country(session: AsyncSession, tenant_id: uuid.UUID) -> list[tuple]:
    # geo_country can be null when enrichment degraded, that null still
    # groups into its own bucket, which is the honest answer, not an error.
    result = await session.execute(
        select(Submission.geo_country, func.count(Submission.id))
        .where(
            Submission.tenant_id == tenant_id,
            Submission.status == SubmissionStatus.VALID,
        )
        .group_by(Submission.geo_country)
    )
    return result.all()