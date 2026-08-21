import asyncio
import logging
import uuid

from pydantic import BaseModel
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


async def create_submission(
    session: AsyncSession,
    widget_id: uuid.UUID,
    form_data: dict,
    ip_address: str,
) -> Submission:
    widget = await widget_repository.get_by_id(session, widget_id)
    if widget is None:
        raise WidgetNotFoundError()

    schema_cls = FORM_DATA_SCHEMAS[widget.type]
    # Raises pydantic.ValidationError on a shape mismatch, left
    # uncaught here so the router decides how to turn it into a response.
    validated_data = schema_cls.model_validate(form_data)

    # Never raises, a dead or slow provider degrades to no geo data
    # instead of ever blocking the submission from being saved.
    geo_result = await geo_service.enrich(ip_address)

    submission = await submission_repository.create(
        session,
        widget_id=widget.id,
        tenant_id=widget.tenant_id,
        form_data=validated_data.model_dump(),
        ip_address=ip_address,
        geo_country=geo_result.country if geo_result else None,
        geo_city=geo_result.city if geo_result else None,
    )
    await session.commit()

    # Run on a thread since smtplib blocks, and caught broadly on
    # purpose, the submission above is already committed, no failure
    # from here should ever be able to take that back or fail the request.
    try:
        await asyncio.to_thread(
            email_service.send_confirmation, validated_data.email, widget.title
        )
    except Exception as exc:
        logger.warning("Confirmation email failed for widget %s: %s", widget.id, exc)

    return submission