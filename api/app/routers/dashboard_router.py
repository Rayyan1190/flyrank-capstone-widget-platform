import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth_middleware import get_current_tenant_id
from app.schemas.dashboard import DashboardStats, PaginatedSubmissions
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/submissions", response_model=PaginatedSubmissions)
async def list_submissions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    items, total = await dashboard_service.list_submissions(session, tenant_id, limit, offset)
    return PaginatedSubmissions(items=items, total=total, limit=limit, offset=offset)


@router.get("/stats", response_model=DashboardStats)
async def get_stats(
    tenant_id: uuid.UUID = Depends(get_current_tenant_id),
    session: AsyncSession = Depends(get_db),
):
    return await dashboard_service.get_stats(session, tenant_id)