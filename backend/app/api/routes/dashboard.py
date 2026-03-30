from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user
from app.models import Tenant, User
from app.schemas.dashboard import ChartsResponse, DashboardSummaryResponse, KPIResponse
from app.services.dashboard_service import (
    get_alerts,
    get_charts,
    get_dashboard_summary,
    get_feed,
    get_kpis,
)

router = APIRouter()


@router.get("/kpis", response_model=KPIResponse)
async def kpis(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> KPIResponse:
    data = await get_kpis(db, tenant.id)
    return KPIResponse(**data)


@router.get("/summary", response_model=DashboardSummaryResponse)
async def summary(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await get_dashboard_summary(db, tenant.id, user.id)


@router.get("/charts", response_model=ChartsResponse)
async def charts(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await get_charts(db, tenant.id)


@router.get("/alerts")
async def alerts(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await get_alerts(db, tenant.id, user.id)


@router.get("/feed")
async def feed(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await get_feed(db, tenant.id)
