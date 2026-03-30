import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_get, cache_set
from app.models import (
    AgentConfig,
    Contact,
    ContactStatus,
    Conversation,
    ConversationStatus,
    Deal,
    DealStatus,
    Event,
    Notification,
)

DONUT_COLORS = [
    "#3B82F6",
    "#0EA5E9",
    "#F59E0B",
    "#10B981",
    "#8B5CF6",
    "#EF4444",
]


def _day_range(days: int) -> tuple[datetime, datetime]:
    now = datetime.utcnow()
    start = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return start, now


async def get_kpis(db: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    cache_key = f"kpis:{tenant_id}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    contacts_row = (
        await db.execute(
            select(
                func.count(Contact.id).label("total_contacts"),
                func.count(Contact.id)
                .filter(Contact.created_at >= month_start)
                .label("new_contacts_month"),
            ).where(Contact.tenant_id == tenant_id)
        )
    ).one()

    deals_row = (
        await db.execute(
            select(
                func.count(Deal.id)
                .filter(Deal.status == DealStatus.open)
                .label("active_deals"),
                func.count(Deal.id)
                .filter(and_(Deal.status == DealStatus.won, Deal.closed_at >= month_start))
                .label("deals_won_month"),
                func.coalesce(
                    func.sum(Deal.value).filter(
                        and_(Deal.status == DealStatus.won, Deal.closed_at >= month_start)
                    ),
                    0,
                ).label("revenue_month"),
                func.count(Deal.id)
                .filter(Deal.status == DealStatus.won)
                .label("won_count"),
                func.count(Deal.id)
                .filter(Deal.status == DealStatus.lost)
                .label("lost_count"),
            ).where(Deal.tenant_id == tenant_id)
        )
    ).one()

    active_conversations = (
        await db.execute(
            select(
                func.count(Conversation.id).filter(
                    Conversation.status.in_(
                        [ConversationStatus.active, ConversationStatus.waiting]
                    )
                )
            ).where(Conversation.tenant_id == tenant_id)
        )
    ).scalar_one()

    agent_row = (
        await db.execute(
            select(
                func.coalesce(func.sum(AgentConfig.resolved_by_ai), 0),
                func.coalesce(func.sum(AgentConfig.total_conversations), 0),
            ).where(AgentConfig.tenant_id == tenant_id)
        )
    ).one()

    total_closed = deals_row.won_count + deals_row.lost_count
    resolved_ai, total_convs = agent_row
    kpis = {
        "total_contacts": contacts_row.total_contacts,
        "new_contacts_month": contacts_row.new_contacts_month,
        "active_deals": deals_row.active_deals,
        "deals_won_month": deals_row.deals_won_month,
        "revenue_month": float(deals_row.revenue_month),
        "conversion_rate": round((deals_row.won_count / total_closed * 100) if total_closed else 0, 1),
        "active_conversations": active_conversations,
        "ai_resolution_rate": round((resolved_ai / total_convs * 100) if total_convs else 0, 1),
    }
    await cache_set(cache_key, kpis, ttl=300)
    return kpis


async def get_charts(db: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    cache_key = f"charts:{tenant_id}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    start_30d, now = _day_range(30)

    contact_rows = (
        await db.execute(
            select(
                func.date_trunc("day", Contact.created_at).label("bucket"),
                func.count(Contact.id).label("count"),
            )
            .where(Contact.tenant_id == tenant_id, Contact.created_at >= start_30d)
            .group_by("bucket")
            .order_by("bucket")
        )
    ).all()
    conversation_rows = (
        await db.execute(
            select(
                func.date_trunc("day", Conversation.created_at).label("bucket"),
                func.count(Conversation.id).label("count"),
            )
            .where(Conversation.tenant_id == tenant_id, Conversation.created_at >= start_30d)
            .group_by("bucket")
            .order_by("bucket")
        )
    ).all()
    deal_rows = (
        await db.execute(
            select(
                func.date_trunc("day", Deal.created_at).label("bucket"),
                func.count(Deal.id).label("count"),
            )
            .where(Deal.tenant_id == tenant_id, Deal.created_at >= start_30d)
            .group_by("bucket")
            .order_by("bucket")
        )
    ).all()

    contact_map = {row.bucket.date(): row.count for row in contact_rows}
    conversation_map = {row.bucket.date(): row.count for row in conversation_rows}
    deal_map = {row.bucket.date(): row.count for row in deal_rows}

    area = []
    for offset in range(30):
        day_dt = (start_30d + timedelta(days=offset)).date()
        area.append(
            {
                "day": day_dt.strftime("%d/%m"),
                "contactos": contact_map.get(day_dt, 0),
                "conversaciones": conversation_map.get(day_dt, 0),
                "deals": deal_map.get(day_dt, 0),
            }
        )

    donut_rows = (
        await db.execute(
            select(Deal.stage, func.count(Deal.id).label("count"))
            .where(Deal.tenant_id == tenant_id, Deal.status == DealStatus.open)
            .group_by(Deal.stage)
            .order_by(func.count(Deal.id).desc(), Deal.stage.asc())
        )
    ).all()

    donut = [
        {
            "name": row.stage,
            "value": row.count,
            "color": DONUT_COLORS[index % len(DONUT_COLORS)],
        }
        for index, row in enumerate(donut_rows)
    ]

    charts = {"area": area, "donut": donut}
    await cache_set(cache_key, charts, ttl=300)
    return charts


async def get_alerts(db: AsyncSession, tenant_id: uuid.UUID, user_id: uuid.UUID) -> list[Any]:
    """Alertas dinámicas basadas en datos reales del tenant."""
    alerts = []

    two_hours_ago = datetime.utcnow() - timedelta(hours=2)
    waiting_count = (
        await db.execute(
            select(func.count(Conversation.id)).where(
                Conversation.tenant_id == tenant_id,
                Conversation.status == ConversationStatus.waiting,
                Conversation.last_message_at <= two_hours_ago,
            )
        )
    ).scalar_one()
    if waiting_count > 0:
        alerts.append(
            {
                "id": f"alert-waiting-{tenant_id}",
                "type": "warning",
                "title": f"{waiting_count} conversación(es) sin respuesta",
                "message": f"Hay {waiting_count} conversaciones esperando respuesta por más de 2 horas.",
                "action_url": "/conversations",
                "created_at": datetime.utcnow().isoformat(),
            }
        )

    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    low_score_count = (
        await db.execute(
            select(func.count(Contact.id)).where(
                Contact.tenant_id == tenant_id,
                Contact.score < 20,
                Contact.updated_at <= thirty_days_ago,
                Contact.status == ContactStatus.active,
            )
        )
    ).scalar_one()
    if low_score_count > 0:
        alerts.append(
            {
                "id": f"alert-lowscore-{tenant_id}",
                "type": "info",
                "title": "Contactos con baja actividad",
                "message": f"{low_score_count} contactos tienen score bajo y no tuvieron actividad en 30 días.",
                "action_url": "/contacts",
                "created_at": datetime.utcnow().isoformat(),
            }
        )

    ninety_days_ago = datetime.utcnow() - timedelta(days=90)
    stale_deals = (
        await db.execute(
            select(func.count(Deal.id)).where(
                Deal.tenant_id == tenant_id,
                Deal.status == DealStatus.open,
                Deal.updated_at <= ninety_days_ago,
            )
        )
    ).scalar_one()
    if stale_deals > 0:
        alerts.append(
            {
                "id": f"alert-stale-deals-{tenant_id}",
                "type": "warning",
                "title": "Deals sin actividad",
                "message": f"{stale_deals} deal(s) llevan más de 90 días sin actualización.",
                "action_url": "/pipeline",
                "created_at": datetime.utcnow().isoformat(),
            }
        )

    result = await db.execute(
        select(Notification).where(
            Notification.tenant_id == tenant_id,
            Notification.user_id == user_id,
            Notification.is_read == False,  # noqa: E712
        ).order_by(Notification.created_at.desc()).limit(5)
    )
    for notif in result.scalars().all():
        alerts.append(
            {
                "id": str(notif.id),
                "type": notif.type.value if hasattr(notif.type, "value") else notif.type,
                "title": notif.title,
                "message": notif.message,
                "action_url": notif.action_url,
                "created_at": notif.created_at.isoformat(),
            }
        )

    return alerts


async def get_feed(db: AsyncSession, tenant_id: uuid.UUID, limit: int = 20) -> list[Any]:
    result = await db.execute(
        select(Event)
        .where(Event.tenant_id == tenant_id)
        .order_by(Event.created_at.desc())
        .limit(limit)
    )
    events = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "type": e.type.value if hasattr(e.type, "value") else e.type,
            "description": e.description,
            "entity_id": str(e.entity_id) if e.entity_id else None,
            "entity_type": e.entity_type.value if e.entity_type and hasattr(e.entity_type, "value") else e.entity_type,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]


async def get_dashboard_summary(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
) -> dict[str, Any]:
    cache_key = f"dashboard-summary:{tenant_id}:{user_id}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    summary = {
        "kpis": await get_kpis(db, tenant_id),
        "charts": await get_charts(db, tenant_id),
        "alerts": await get_alerts(db, tenant_id, user_id),
        "feed": await get_feed(db, tenant_id),
    }
    await cache_set(cache_key, summary, ttl=60)
    return summary
