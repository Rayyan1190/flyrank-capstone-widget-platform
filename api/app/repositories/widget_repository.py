import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.widget import Widget


async def create(session: AsyncSession, tenant_id: uuid.UUID, **fields) -> Widget:
    widget = Widget(tenant_id=tenant_id, **fields)
    session.add(widget)
    await session.flush()
    return widget


async def list_by_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> list[Widget]:
    result = await session.execute(
        select(Widget).where(Widget.tenant_id == tenant_id)
    )
    return list(result.scalars().all())


async def get_by_id_for_tenant(
    session: AsyncSession, widget_id: uuid.UUID, tenant_id: uuid.UUID
) -> Widget | None:
    # tenant_id is filtered in the query itself, not checked after the
    # fact, so a widget belonging to another tenant is never even loaded.
    result = await session.execute(
        select(Widget).where(Widget.id == widget_id, Widget.tenant_id == tenant_id)
    )
    return result.scalar_one_or_none()


async def get_by_id(session: AsyncSession, widget_id: uuid.UUID) -> Widget | None:
    # No tenant filter on purpose, the public submission and delivery
    # routes have no tenant context to filter by, the widget id alone
    # is the public identifier a visitor's browser knows.
    return await session.get(Widget, widget_id)


async def update(session: AsyncSession, widget: Widget, **fields) -> Widget:
    for key, value in fields.items():
        if value is not None:
            setattr(widget, key, value)
    # Editing a widget changes what visitors will render, so the version
    # bumps here to force browsers to fetch the new config, not a stale one.
    widget.version += 1
    await session.flush()
    return widget


async def delete(session: AsyncSession, widget: Widget) -> None:
    await session.delete(widget)
    await session.flush()