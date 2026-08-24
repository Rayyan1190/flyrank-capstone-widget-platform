from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import WidgetNotFoundError
from app.core.rate_limiter import limiter
from app.database import get_db
from app.schemas.submission import SubmissionRequest
from app.services import submission_service

router = APIRouter(prefix="/submissions", tags=["submissions"])

# A real form submission is small, this cap exists to reject a flood
# style oversized body before it ever reaches JSON parsing or the database.
MAX_BODY_BYTES = 10_000


@router.post("", status_code=status.HTTP_200_OK)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def submit(
    request: Request,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
):
    raw_body = await request.body()

    # Checked on raw bytes first, on purpose, so an oversized payload
    # never reaches Pydantic parsing, which would spend cpu on data
    # that is going to be rejected anyway.
    if len(raw_body) > MAX_BODY_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Payload too large"
        )

    try:
        payload = SubmissionRequest.model_validate_json(raw_body)
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    # Checked before real field validation, on purpose, so a bot gets
    # back the exact same success response whether its other fields
    # were valid or garbage, it never learns what gave it away.
    if payload.honeypot:
        return {"status": "accepted"}

    # Falls back to a placeholder only if the server genuinely never
    # set a client, both real requests and the test transport provide one.
    ip_address = request.client.host if request.client else "unknown"

    try:
        await submission_service.create_submission(
            session,
            payload.widget_id,
            payload.form_data,
            ip_address,
            background_tasks,
            idempotency_key=payload.idempotency_key,
        )
    except WidgetNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Widget not found")
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    # The email side effect still comes later, everything else in the
    # design doc's submission flow now actually runs on this path.
    return {"status": "accepted"}