"""
Tareas programadas con Celery Beat.
Ejecutar con:
    celery -A app.tasks.scheduler worker -B --loglevel=info
"""
import asyncio
from datetime import datetime, timedelta

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "agentcrm",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Asuncion",
    enable_utc=True,
    beat_schedule={
        # Recordatorios de renovación — 8am Paraguay (UTC-4 = 12:00 UTC)
        "renewal-reminders-daily": {
            "task": "app.tasks.scheduler.renewal_reminders",
            "schedule": crontab(hour=12, minute=0),
        },
        # Scoring de leads — cada 6 horas
        "lead-scorer-6h": {
            "task": "app.tasks.scheduler.lead_scorer",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        # Precalentar cache de dashboard — cada 5 minutos
        "dashboard-warmer-5m": {
            "task": "app.tasks.scheduler.dashboard_warmer",
            "schedule": crontab(minute="*/5"),
        },
        # Alertas de inactividad — cada hora
        "inactivity-alerts-1h": {
            "task": "app.tasks.scheduler.inactivity_alerts",
            "schedule": crontab(minute=0),
        },
    },
)


def _run_async(coro):
    """Helper para correr corutinas desde Celery."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.scheduler.renewal_reminders", bind=True, max_retries=3)
def renewal_reminders(self):
    """
    Corre diariamente a las 8am Paraguay.
    Busca deals que están próximos a vencer (end_date en los próximos 7 días)
    y envía notificaciones a los agentes asignados.
    """
    async def _run():
        from app.core.database import AsyncSessionLocal
        from sqlalchemy import select
        from app.models import Deal, DealStatus, Notification, NotificationType, User
        import uuid

        async with AsyncSessionLocal() as db:
            tomorrow = datetime.utcnow() + timedelta(days=7)
            today = datetime.utcnow().date()

            result = await db.execute(
                select(Deal).where(
                    Deal.status == DealStatus.open,
                    Deal.end_date.isnot(None),
                    Deal.end_date <= tomorrow.date(),
                    Deal.end_date >= today,
                )
            )
            expiring_deals = result.scalars().all()

            # Cargar admins de cada tenant para notificar
            tenant_admins: dict[str, User] = {}
            for deal in expiring_deals:
                tid = str(deal.tenant_id)
                if tid not in tenant_admins:
                    admin_result = await db.execute(
                        select(User).where(
                            User.tenant_id == deal.tenant_id,
                            User.role == "admin",
                            User.is_active == True,  # noqa: E712
                        ).limit(1)
                    )
                    admin = admin_result.scalar_one_or_none()
                    if admin:
                        tenant_admins[tid] = admin

                admin = tenant_admins.get(tid)
                if admin:
                    days_left = (deal.end_date - today).days
                    db.add(Notification(
                        id=uuid.uuid4(),
                        tenant_id=deal.tenant_id,
                        user_id=admin.id,
                        type=NotificationType.warning,
                        title=f"Deal por vencer: {deal.deal_number}",
                        message=f"El deal '{deal.title}' vence en {days_left} día(s).",
                        action_url=f"/pipeline",
                        is_read=False,
                    ))

            await db.commit()
            return len(expiring_deals)

    return _run_async(_run())


@celery_app.task(name="app.tasks.scheduler.lead_scorer", bind=True, max_retries=3)
def lead_scorer(self):
    """
    Recalcula el score de leads cada 6 horas.
    Factores:
    - Tiene email: +10
    - Tiene deals activos: +20
    - Tiene conversaciones recientes: +15
    - Fue asignado a agente: +5
    - Actividad en últimos 7 días: +15
    - Sin actividad en 30 días: -20
    """
    async def _run():
        from app.core.database import AsyncSessionLocal
        from sqlalchemy import select, func
        from app.models import Contact, Deal, DealStatus, Conversation, ConversationStatus

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Contact).where(Contact.status == "active")
            )
            contacts = result.scalars().all()
            updated = 0

            seven_days_ago = datetime.utcnow() - timedelta(days=7)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)

            for contact in contacts:
                score = 0

                if contact.email:
                    score += 10
                if contact.assigned_agent_id:
                    score += 5
                if contact.document_number:
                    score += 5

                # Deals activos
                deals_result = await db.execute(
                    select(func.count(Deal.id)).where(
                        Deal.contact_id == contact.id,
                        Deal.status == DealStatus.open,
                    )
                )
                active_deals = deals_result.scalar_one()
                if active_deals > 0:
                    score += min(active_deals * 20, 40)

                # Conversaciones recientes
                conv_result = await db.execute(
                    select(func.count(Conversation.id)).where(
                        Conversation.contact_id == contact.id,
                        Conversation.last_message_at >= seven_days_ago,
                    )
                )
                recent_convs = conv_result.scalar_one()
                if recent_convs > 0:
                    score += 15

                # Penalizar inactividad
                if contact.updated_at < thirty_days_ago:
                    score -= 20

                # Clamp entre 0 y 100
                contact.score = max(0, min(100, score))
                updated += 1

            await db.commit()
            return updated

    return _run_async(_run())


@celery_app.task(name="app.tasks.scheduler.dashboard_warmer", bind=True)
def dashboard_warmer(self):
    """
    Precalienta el cache Redis con KPIs y charts cada 5 minutos.
    Evita que el primer usuario en entrar espere el cómputo completo.
    """
    async def _run():
        from app.core.database import AsyncSessionLocal
        from sqlalchemy import select
        from app.models import Tenant
        from app.services.dashboard_service import get_kpis, get_charts
        from app.core.redis import cache_delete

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Tenant).where(Tenant.is_active == True)  # noqa: E712
            )
            tenants = result.scalars().all()

            warmed = 0
            for tenant in tenants:
                try:
                    await cache_delete(f"kpis:{tenant.id}")
                    await cache_delete(f"charts:{tenant.id}")
                    await get_kpis(db, tenant.id)
                    await get_charts(db, tenant.id)
                    warmed += 1
                except Exception:
                    pass

            return warmed

    return _run_async(_run())


@celery_app.task(name="app.tasks.scheduler.inactivity_alerts", bind=True)
def inactivity_alerts(self):
    """
    Cada hora: detecta conversaciones en waiting > 2h y genera notificaciones.
    """
    async def _run():
        from app.core.database import AsyncSessionLocal
        from sqlalchemy import select, func
        from app.models import (
            Conversation, ConversationStatus, Tenant, User,
            Notification, NotificationType,
        )
        import uuid

        two_hours_ago = datetime.utcnow() - timedelta(hours=2)

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(
                    Conversation.tenant_id,
                    func.count(Conversation.id).label("cnt"),
                ).where(
                    Conversation.status == ConversationStatus.waiting,
                    Conversation.last_message_at <= two_hours_ago,
                ).group_by(Conversation.tenant_id)
            )
            rows = result.all()
            created = 0

            for row in rows:
                tenant_id = row[0]
                cnt = row[1]

                # Buscar admin del tenant
                admin_result = await db.execute(
                    select(User).where(
                        User.tenant_id == tenant_id,
                        User.role == "admin",
                        User.is_active == True,  # noqa: E712
                    ).limit(1)
                )
                admin = admin_result.scalar_one_or_none()
                if not admin:
                    continue

                db.add(Notification(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    user_id=admin.id,
                    type=NotificationType.warning,
                    title=f"{cnt} conversación(es) sin respuesta",
                    message=f"Hay {cnt} conversaciones esperando hace más de 2 horas.",
                    action_url="/conversations",
                    is_read=False,
                ))
                created += 1

            await db.commit()
            return created

    return _run_async(_run())
