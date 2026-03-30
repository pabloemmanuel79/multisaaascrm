import hashlib
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user, require_role
from app.models import AgentConfig, Tenant, User
from app.schemas.agent import (
    AgentConfigResponse,
    AgentConfigUpdate,
    AgentTestRequest,
    AgentTestResponse,
)

router = APIRouter()


@router.get("/config", response_model=list[AgentConfigResponse])
async def get_agent_configs(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> list[AgentConfigResponse]:
    result = await db.execute(
        select(AgentConfig).where(AgentConfig.tenant_id == tenant.id)
    )
    configs = result.scalars().all()
    return [AgentConfigResponse.model_validate(c) for c in configs]


@router.put("/config/{name}", response_model=AgentConfigResponse)
async def update_agent_config(
    name: str,
    data: AgentConfigUpdate,
    user: User = Depends(require_role("admin")),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> AgentConfigResponse:
    result = await db.execute(
        select(AgentConfig).where(
            AgentConfig.tenant_id == tenant.id,
            AgentConfig.name == name,
        )
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Configuración de agente no encontrada"},
        )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(config, field, value)

    return AgentConfigResponse.model_validate(config)


@router.post("/test", response_model=AgentTestResponse)
async def test_agent(
    data: AgentTestRequest,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> AgentTestResponse:
    # Cargar configuración del agente
    result = await db.execute(
        select(AgentConfig).where(
            AgentConfig.tenant_id == tenant.id,
            AgentConfig.name == data.agent_name,
        )
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": f"Agente '{data.agent_name}' no encontrado"},
        )

    start = time.time()

    # Respuestas demo por industria cuando OpenAI no está configurado
    DEMO_RESPONSES: dict[str, list[str]] = {
        "insurance": [
            "¡Hola! Claro, te ayudo con la cotización. ¿Me podés decir el año y modelo del vehículo?",
            "Perfecto. Para ese vehículo tenemos coberturas desde Gs. 850.000/mes (básica) hasta Gs. 1.800.000/mes (todo riesgo). ¿Querés que te detalle las coberturas?",
            "El plan Todo Riesgo incluye: daños propios, robo total/parcial, responsabilidad civil, asistencia 24/7 y auto sustituto. ¿Te envío la propuesta formal?",
        ],
        "healthcare": [
            "¡Hola! Con gusto te ayudo. ¿Para qué fecha preferís el turno? Tenemos disponibilidad lunes a viernes de 8 a 17hs.",
            "Perfecto. Tenemos disponibilidad el martes a las 9:00, 10:30 y 14:00. ¿Cuál te queda mejor?",
            "Listo, te agendé el turno. Te mando un recordatorio el día anterior. ¿Necesitás algo más?",
        ],
        "realestate": [
            "¡Hola! Tenemos varias opciones. ¿Cuántas habitaciones necesitás y preferís zona norte o céntrica?",
            "Tengo 3 opciones en esa zona entre 95.000 y 118.000 USD. Todos con garage y amenities. ¿Querés que te pase las fotos y coordine una visita?",
            "¡Genial! Te armé agenda para el sábado: 10hs primera propiedad, 11:30 segunda. ¿Te va bien?",
        ],
        "education": [
            "¡Hola! La Tecnicatura tiene duración de 2 años y medio. Modalidad presencial y virtual. Arancel: Gs. 450.000/mes. ¿Querés más detalles?",
            "Las inscripciones están abiertas. El proceso es online, solo necesitás tu cédula y diploma. ¿Empezamos?",
            "¡Perfecto! Te mando el link del formulario. Una vez completado te contactamos en menos de 24hs para confirmar tu vacante.",
        ],
    }

    # Llamar al agente real si OpenAI está configurado
    try:
        from app.core.config import settings as app_settings
        if not app_settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY no configurado — usando respuesta demo")

        from app.agents.router import get_agent_for_tenant

        # Crear contacto ficticio para el test
        class _FakeContact:
            id = uuid.UUID("00000000-0000-0000-0000-000000000001")
            full_name = "Usuario de Prueba"
            phone_whatsapp = "+595981000000"
            assigned_agent_id = None

        agent = get_agent_for_tenant(tenant)
        response_text = await agent.process_message(
            conversation_id="test-" + str(uuid.uuid4())[:8],
            message=data.message,
            tenant=tenant,
            contact=_FakeContact(),
        )
    except Exception:
        industry_str = tenant.industry.value if hasattr(tenant.industry, "value") else str(tenant.industry)
        responses = DEMO_RESPONSES.get(industry_str, ["¡Hola! ¿En qué te puedo ayudar?"])
        idx = int(hashlib.md5(data.message.encode()).hexdigest(), 16) % len(responses)
        response_text = responses[idx]

    latency_ms = int((time.time() - start) * 1000)
    return AgentTestResponse(response=response_text, latency_ms=latency_ms)
