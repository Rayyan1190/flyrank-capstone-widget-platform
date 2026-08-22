import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.submission import Submission, SubmissionStatus
from app.repositories import submission_repository
from app.schemas.dashboard import CountryStat, DashboardStats, WidgetStat


async def list_submissions(
    session: AsyncSession, tenant_id: uuid.UUID, limit: int, offset: int
) -> tuple[list[Submission], int]:
    items = await submission_repository.list_by_tenant(session, tenant_id, limit, offset)
    total = await submission_repository.count_by_tenant(session, tenant_id)
    return items, total


async def get_stats(session: AsyncSession, tenant_id: uuid.UUID) -> DashboardStats:
    total_submissions = await submission_repository.count_by_tenant_and_status(
        session, tenant_id, SubmissionStatus.VALID
    )
    total_spam_blocked = await submission_repository.count_by_tenant_and_status(
        session, tenant_id, SubmissionStatus.SPAM
    )

    widget_rows = await submission_repository.stats_by_widget(session, tenant_id)
    country_rows = await submission_repository.stats_by_country(session, tenant_id)

    return DashboardStats(
        total_submissions=total_submissions,
        total_spam_blocked=total_spam_blocked,
        by_widget=[
            WidgetStat(widget_id=row[0], widget_title=row[1], submission_count=row[2])
            for row in widget_rows
        ],
        by_country=[
            CountryStat(country=row[0], submission_count=row[1]) for row in country_rows
        ],
    )