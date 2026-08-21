import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import WidgetNotFoundError
from app.database import get_db
from app.middleware.auth_middleware import get_current_tenant_id
from app.schemas.widget import WidgetCreate, WidgetResponse, WidgetUpdate
from app.services import widget_service

router = APIRouter(prefix="/widgets", tags=["widgets"])


@router.post("", response_model=WidgetResponse, status_code=status.HTTP_201_CREATED)
async def create_widget(
    payload: WidgetCreate,
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    return await widget_service.create_widget(session, tenant_id, payload)


@router.get("", response_model=list[WidgetResponse])
async def list_widgets(
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    return await widget_service.list_widgets(session, tenant_id)


@router.get("/{widget_id}", response_model=WidgetResponse)
async def get_widget(
    widget_id: uuid.UUID,
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    try:
        return await widget_service.get_widget(session, tenant_id, widget_id)
    except WidgetNotFoundError:
        # Same 404 whether the widget truly does not exist or belongs
        # to another tenant, so existence can never leak across tenants.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Widget not found")


@router.patch("/{widget_id}", response_model=WidgetResponse)
async def update_widget(
    widget_id: uuid.UUID,
    payload: WidgetUpdate,
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    try:
        return await widget_service.update_widget(session, tenant_id, widget_id, payload)
    except WidgetNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Widget not found")


@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_widget(
    widget_id: uuid.UUID,
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    try:
        await widget_service.delete_widget(session, tenant_id, widget_id)
    except WidgetNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Widget not found")