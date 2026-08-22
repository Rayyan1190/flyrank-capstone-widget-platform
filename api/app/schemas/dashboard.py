import uuid

from pydantic import BaseModel

from app.schemas.submission import SubmissionResponse


class PaginatedSubmissions(BaseModel):
    items: list[SubmissionResponse]
    total: int
    limit: int
    offset: int


class WidgetStat(BaseModel):
    widget_id: uuid.UUID
    widget_title: str
    submission_count: int


class CountryStat(BaseModel):
    # None means enrichment never resolved a country for that group,
    # an honest bucket, not a data quality bug.
    country: str | None
    submission_count: int


class DashboardStats(BaseModel):
    total_submissions: int
    total_spam_blocked: int
    by_widget: list[WidgetStat]
    by_country: list[CountryStat]