import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import WidgetNotFoundError
from app.models.widget import Widget
from app.repositories import widget_repository
from app.schemas.widget import WidgetCreate, WidgetUpdate


async def create_widget(
    session: AsyncSession, tenant_id: uuid.UUID, data: WidgetCreate
) -> Widget:
    widget = await widget_repository.create(session, tenant_id, **data.model_dump())
    await session.commit()
    return widget


async def list_widgets(session: AsyncSession, tenant_id: uuid.UUID) -> list[Widget]:
    return await widget_repository.list_by_tenant(session, tenant_id)


async def get_widget(
    session: AsyncSession, tenant_id: uuid.UUID, widget_id: uuid.UUID
) -> Widget:
    widget = await widget_repository.get_by_id_for_tenant(session, widget_id, tenant_id)
    # Not found and belongs to someone else look identical to the caller,
    # this is what actually stops one tenant from probing another's ids.
    if widget is None:
        raise WidgetNotFoundError()
    return widget


async def update_widget(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    widget_id: uuid.UUID,
    data: WidgetUpdate,
) -> Widget:
    widget = await get_widget(session, tenant_id, widget_id)
    updated = await widget_repository.update(
        session, widget, **data.model_dump(exclude_unset=True)
    )
    await session.commit()
    return updated


async def delete_widget(
    session: AsyncSession, tenant_id: uuid.UUID, widget_id: uuid.UUID
) -> None:
    widget = await get_widget(session, tenant_id, widget_id)
    await widget_repository.delete(session, widget)
    await session.commit()