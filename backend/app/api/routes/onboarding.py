from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user
from app.industry_templates import INDUSTRY_TEMPLATES
from app.models import Contact, Conversation, Deal, Event, Notification, Tenant, Timeline, User
from app.models.tenant import Industry
from app.services.seed import seed_demo_data

router = APIRouter()


@router.get("/industries")
async def list_industries() -> list[dict]:
    """Retorna los templates de industria disponibles."""
    templates = []
    for key, tmpl in INDUSTRY_TEMPLATES.items():
        templates.append({
            "id": key,
            "name": tmpl["name"],
            "description": tmpl["description"],
            "icon": tmpl["icon"],
            "primary_color": tmpl["primary_color"],
            "pipeline_stages": tmpl["pipeline_stages"],
            "custom_fields": tmpl["custom_fields"],
            "demo_available": tmpl["demo_available"],
        })
    return templates


@router.post("/demo/seed")
async def seed_demo(
    body: dict,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Carga datos demo para el tenant actual.
    Útil para demos de ventas.
    """
    industry_str = body.get("industry", tenant.industry.value)

    if industry_str not in [i.value for i in Industry]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": f"Industria '{industry_str}' inválida"},
        )

    try:
        industry = Industry(industry_str)
        stats = await seed_demo_data(db, industry, tenant.id)
        return {
            "message": "Datos de demo cargados exitosamente",
            "stats": stats,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": f"Error al cargar datos demo: {str(e)}"},
        )


# Secreto hardcodeado para el endpoint de reset — solo para demos
_DEMO_RESET_SECRET = "demo-reset-secret-key"


@router.post("/demo/reset")
async def reset_demo(
    x_demo_secret: str = Header(..., alias="X-Demo-Secret"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Borra y recarga todos los datos demo de los 4 rubros.
    Solo accesible con el header X-Demo-Secret correcto.
    Diseñado para resetear el entorno entre demos de inversión.
    """
    if x_demo_secret != _DEMO_RESET_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "Secreto de demo inválido"},
        )

    from sqlalchemy import select
    from app.models import AgentConfig, Message
    from app.services.seed import INDUSTRY_CONFIGS

    results = {}

    for industry, config in INDUSTRY_CONFIGS.items():
        try:
            # Buscar tenant demo existente
            result = await db.execute(
                select(Tenant).where(Tenant.slug == config["tenant_slug"])
            )
            tenant = result.scalar_one_or_none()

            if tenant:
                # Borrar datos anteriores (preservar tenant y usuarios)
                await db.execute(delete(Message).where(Message.tenant_id == tenant.id))
                await db.execute(delete(Conversation).where(Conversation.tenant_id == tenant.id))
                await db.execute(delete(Timeline).where(Timeline.tenant_id == tenant.id))
                await db.execute(delete(Event).where(Event.tenant_id == tenant.id))
                await db.execute(delete(Notification).where(Notification.tenant_id == tenant.id))
                await db.execute(delete(Deal).where(Deal.tenant_id == tenant.id))
                await db.execute(delete(Contact).where(Contact.tenant_id == tenant.id))
                await db.execute(delete(AgentConfig).where(AgentConfig.tenant_id == tenant.id))
                await db.flush()

                # Recargar seed data
                stats = await seed_demo_data(db, industry, tenant.id)
                results[industry.value] = {"status": "reset", **stats}
            else:
                # Crear tenant demo desde cero
                from app.services.seed import create_demo_tenant
                new_tenant, stats = await create_demo_tenant(db, industry)
                results[industry.value] = {"status": "created", **stats}

        except Exception as e:
            results[industry.value] = {"status": "error", "error": str(e)}

    await db.commit()
    return {"message": "Demo reseteado correctamente", "results": results}
