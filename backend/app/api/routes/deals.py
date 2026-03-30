import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user
from app.core.redis import cache_delete_pattern
from app.models import Tenant, User
from app.schemas.deal import (
    DealCreate,
    DealListResponse,
    DealResponse,
    DealStageUpdate,
    PipelineResponse,
    PipelineStageData,
)
from app.services.deal_service import (
    create_deal,
    get_deal_by_id,
    get_deals,
    get_pipeline,
    update_deal_stage,
)

router = APIRouter()


@router.get("", response_model=DealListResponse)
async def list_deals(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: str | None = Query(None),
    stage: str | None = Query(None),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> DealListResponse:
    deals, total = await get_deals(db, tenant.id, page, per_page, status, stage)
    return DealListResponse(
        data=[DealResponse.model_validate(d) for d in deals],
        total=total,
    )


@router.get("/pipeline", response_model=PipelineResponse)
async def pipeline(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> PipelineResponse:
    stages = await get_pipeline(db, tenant.id, tenant.industry.value)
    return PipelineResponse(
        stages=[
            PipelineStageData(
                name=s["name"],
                deals=[DealResponse.model_validate(d) for d in s["deals"]],
                total_value=s["total_value"],
                count=s["count"],
            )
            for s in stages
        ]
    )


@router.post("", response_model=DealResponse, status_code=status.HTTP_201_CREATED)
async def create_deal_endpoint(
    data: DealCreate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> DealResponse:
    deal = await create_deal(db, data, tenant.id, actor_id=user.id)
    await cache_delete_pattern(f"kpis:{tenant.id}")
    return DealResponse.model_validate(deal)


@router.put("/{deal_id}/stage", response_model=DealResponse)
async def update_stage(
    deal_id: uuid.UUID,
    data: DealStageUpdate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> DealResponse:
    deal = await get_deal_by_id(db, deal_id, tenant.id)
    if not deal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )
    deal = await update_deal_stage(db, deal, data.stage, actor_id=user.id)
    await cache_delete_pattern(f"kpis:{tenant.id}")
    return DealResponse.model_validate(deal)
