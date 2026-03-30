import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Deal, DealStatus, Event, EventType, EntityType, Timeline
from app.schemas.deal import DealCreate, DealStageUpdate, DealUpdate


async def _next_deal_number(db: AsyncSession, tenant_id: uuid.UUID) -> str:
    result = await db.execute(
        text("SELECT generate_deal_number(:tid)"),
        {"tid": str(tenant_id)},
    )
    return result.scalar_one()


async def get_deals(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    page: int = 1,
    per_page: int = 20,
    status: str | None = None,
    stage: str | None = None,
) -> tuple[list[Deal], int]:
    query = select(Deal).where(Deal.tenant_id == tenant_id)
    if status:
        query = query.where(Deal.status == status)
    if stage:
        query = query.where(Deal.stage == stage)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(Deal.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_deal_by_id(
    db: AsyncSession, deal_id: uuid.UUID, tenant_id: uuid.UUID
) -> Deal | None:
    result = await db.execute(
        select(Deal).where(Deal.id == deal_id, Deal.tenant_id == tenant_id)
    )
    return result.scalar_one_or_none()


async def create_deal(
    db: AsyncSession,
    data: DealCreate,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID | None = None,
) -> Deal:
    deal_number = await _next_deal_number(db, tenant_id)

    deal = Deal(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        contact_id=data.contact_id,
        deal_number=deal_number,
        stage=data.stage,
        title=data.title,
        value=data.value,
        currency=data.currency,
        custom_fields=data.custom_fields,
        probability=10,
        status=DealStatus.open,
        start_date=data.start_date,
        end_date=data.end_date,
    )
    db.add(deal)
    await db.flush()

    db.add(Timeline(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        contact_id=data.contact_id,
        event_type="deal_created",
        description=f"Deal creado: {deal.title} — etapa {deal.stage}",
        entity_id=deal.id,
        entity_type="deal",
        actor_id=actor_id,
        metadata={"value": str(deal.value), "currency": deal.currency},
    ))
    db.add(Event(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        type=EventType.deal_created,
        entity_id=deal.id,
        entity_type=EntityType.deal,
        description=f"Deal creado: {deal.title}",
        actor_id=actor_id,
    ))

    return deal


async def update_deal_stage(
    db: AsyncSession,
    deal: Deal,
    new_stage: str,
    actor_id: uuid.UUID | None = None,
) -> Deal:
    old_stage = deal.stage
    deal.stage = new_stage

    # Ajustar probabilidad por posición en el pipeline
    # El backend completa con la lógica de IA real
    deal.probability = min(deal.probability + 15, 95)

    if new_stage.lower() in ("cierre", "ganado", "póliza activa", "egresado", "seguimiento"):
        deal.status = DealStatus.won
        deal.closed_at = datetime.utcnow()
        deal.probability = 100
        event_type = EventType.deal_won
        description = f"Deal ganado: {deal.title} — {deal.currency} {deal.value:,.0f}"
    else:
        event_type = EventType.deal_stage_changed
        description = f"Etapa cambiada: {old_stage} → {new_stage}"

    db.add(Timeline(
        id=uuid.uuid4(),
        tenant_id=deal.tenant_id,
        contact_id=deal.contact_id,
        event_type="deal_stage_changed",
        description=description,
        entity_id=deal.id,
        entity_type="deal",
        actor_id=actor_id,
        metadata={"from": old_stage, "to": new_stage},
    ))
    db.add(Event(
        id=uuid.uuid4(),
        tenant_id=deal.tenant_id,
        type=event_type,
        entity_id=deal.id,
        entity_type=EntityType.deal,
        description=description,
        actor_id=actor_id,
    ))

    return deal


async def get_pipeline(
    db: AsyncSession, tenant_id: uuid.UUID, industry: str
) -> list[dict[str, Any]]:
    from app.industry_templates import get_pipeline_stages
    stages = get_pipeline_stages(industry)

    result = await db.execute(
        select(Deal).where(
            Deal.tenant_id == tenant_id,
            Deal.status == DealStatus.open,
        )
    )
    all_deals = result.scalars().all()

    pipeline = []
    for stage in stages:
        stage_deals = [d for d in all_deals if d.stage == stage]
        pipeline.append({
            "name": stage,
            "deals": stage_deals,
            "total_value": sum(float(d.value) for d in stage_deals),
            "count": len(stage_deals),
        })
    return pipeline
