import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.submission import SubmissionStatus


class SignupFormData(BaseModel):
    # max_length here is what turns an oversized single field into a
    # clean validation error instead of an unbounded string hitting the database.
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr


class CtaPopoverFormData(BaseModel):
    email: EmailStr


class SubmissionRequest(BaseModel):
    widget_id: uuid.UUID
    # Kept as a raw dict here, the actual shape is only known once the
    # widget's type is looked up, so it is validated a second time in
    # the service layer against the type specific schema above.
    form_data: dict
    # A field the rendered widget hides from human eyes with CSS, a
    # bot that blindly fills every input ends up filling this one too.
    # Kept outside form_data on purpose, it is not real submission data.
    honeypot: str = Field(default="", max_length=255)
    # Optional, client generated. Sending the same key on a retried
    # request returns the original result instead of creating a duplicate.
    idempotency_key: str | None = Field(default=None, max_length=255)


class SubmissionResponse(BaseModel):
    # Owner facing, no tenant_id, the caller already knows it is their
    # own dashboard, repeating it back adds nothing.
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    widget_id: uuid.UUID
    form_data: dict
    ip_address: str
    geo_country: str | None
    geo_city: str | None
    status: SubmissionStatus
    created_at: datetime