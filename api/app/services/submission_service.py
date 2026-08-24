import asyncio
import logging
import uuid

from fastapi import BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import WidgetNotFoundError
from app.models.submission import Submission
from app.models.widget import WidgetType
from app.repositories import submission_repository, widget_repository
from app.schemas.submission import CtaPopoverFormData, SignupFormData
from app.services import email_service, geo_service

logger = logging.getLogger(__name__)

# The field set a submission must match is decided by the widget's
# type, not by the widget's own stored form_fields json, this keeps
# validation fixed and deterministic instead of dynamic per widget.
FORM_DATA_SCHEMAS: dict[WidgetType, type[BaseModel]] = {
    WidgetType.SIGNUP: SignupFormData,
    WidgetType.CTA_POPOVER: CtaPopoverFormData,
}

EMAIL_MAX_ATTEMPTS = 3


async def create_submission(
    session: AsyncSession,
    widget_id: uuid.UUID,
    form_data: dict,
    ip_address: str,
    background_tasks: BackgroundTasks,
    idempotency_key: str | None = None,
) -> Submission:
    widget = await widget_repository.get_by_id(session, widget_id)
    if widget is None:
        raise WidgetNotFoundError()

    if idempotency_key:
        existing = await submission_repository.get_by_widget_and_idempotency_key(
            session, widget.id, idempotency_key
        )
        if existing is not None:
            # A retried request with the same key is a total no op
            # beyond returning what already happened, no second
            # validation, no second geo lookup, no second email.
            return existing

    schema_cls = FORM_DATA_SCHEMAS[widget.type]
    # Raises pydantic.ValidationError on a shape mismatch, left
    # uncaught here so the router decides how to turn it into a response.
    validated_data = schema_cls.model_validate(form_data)

    # Never raises, a dead or slow provider degrades to no geo data
    # instead of ever blocking the submission from being saved.
    geo_result = await geo_service.enrich(ip_address)

    try:
        submission = await submission_repository.create(
            session,
            widget_id=widget.id,
            tenant_id=widget.tenant_id,
            form_data=validated_data.model_dump(),
            ip_address=ip_address,
            geo_country=geo_result.country if geo_result else None,
            geo_city=geo_result.city if geo_result else None,
            idempotency_key=idempotency_key,
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        # The partial unique index only ever fires when a key was
        # actually sent, anything else is a genuine, unexpected error
        # and must not be swallowed as if it were a harmless retry race.
        if not idempotency_key:
            raise
        # Lost a race against a concurrent identical retry, the other
        # request's row is the real result, not an error to surface.
        return await submission_repository.get_by_widget_and_idempotency_key(
            session, widget.id, idempotency_key
        )

    # Scheduled to run after the response is already sent, the visitor
    # never waits on this, and the submission above is already
    # committed regardless of whether this ever succeeds.
    background_tasks.add_task(
        _send_confirmation_with_retry, validated_data.email, widget.title, widget.id
    )

    return submission


async def _send_confirmation_with_retry(
    to_email: str, widget_title: str, widget_id: uuid.UUID
) -> None:
    last_error: Exception | None = None

    for attempt in range(1, EMAIL_MAX_ATTEMPTS + 1):
        try:
            # Run on a thread since smtplib blocks, this task already
            # runs off the request path, but the event loop still
            # serves other requests while this sleeps or connects.
            await asyncio.to_thread(email_service.send_confirmation, to_email, widget_title)
            return
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Confirmation email attempt %s/%s failed for widget %s: %s",
                attempt,
                EMAIL_MAX_ATTEMPTS,
                widget_id,
                exc,
            )
            if attempt < EMAIL_MAX_ATTEMPTS:
                await asyncio.sleep(0.1 * attempt)

    # The failure alert, loud and findable in the logs, the submission
    # itself was already saved and returned successfully regardless.
    logger.error(
        "Confirmation email permanently failed after %s attempts for widget %s, recipient %s: %s",
        EMAIL_MAX_ATTEMPTS,
        widget_id,
        to_email,
        last_error,
    )