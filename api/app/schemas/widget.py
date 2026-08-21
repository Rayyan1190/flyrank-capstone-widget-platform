import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.widget import WidgetType


class WidgetCreate(BaseModel):
    type: WidgetType
    title: str
    description: str | None = None
    form_fields: dict
    button_text: str = "Submit"
    display_options: dict | None = None


class WidgetUpdate(BaseModel):
    # Every field optional, PATCH only touches what the owner actually sent.
    title: str | None = None
    description: str | None = None
    form_fields: dict | None = None
    button_text: str | None = None
    display_options: dict | None = None


class WidgetResponse(BaseModel):
    # Lets Pydantic read straight off the SQLAlchemy model instead of
    # requiring a manual dict conversion in every route.
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    type: WidgetType
    title: str
    description: str | None
    form_fields: dict
    button_text: str
    display_options: dict | None
    version: int
    created_at: datetime