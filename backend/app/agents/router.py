"""
Router de agentes — punto central de despacho de mensajes.

Flujo:
  1. Verifica si hay estado activo en Redis para la conversación
  2. Si existe → continúa con el agente que inició el flujo
  3. Si no   → llama al Orchestrator para clasificar intención
  4. Instancia el agente correcto según rubro + intención
  5. Retorna AgentResponse
"""
from __future__ import annotations

import logging
from typing import Any

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)


# ─── Registro de agentes por industria ───────────────────────────────────────
# Clave: (industry, agent_name)  → clase del agente

def _build_registry() -> dict[tuple[str, str], type[BaseAgent]]:
    """
    Construye el registro perezosamente para evitar imports circulares
    y errores en entornos donde no todas las dependencias están instaladas.
    """
    registry: dict[tuple[str, str], type[BaseAgent]] = {}

    try:
        from app.agents.insurance.quoter import QuoterAgent
        from app.agents.insurance.claims import ClaimsAgent
        from app.agents.insurance.renewals import RenewalsAgent
        from app.agents.insurance.acquisition import AcquisitionAgent
        registry[("insurance", "QuoterAgent")] = QuoterAgent
        registry[("insurance", "ClaimsAgent")] = ClaimsAgent
        registry[("insurance", "RenewalsAgent")] = RenewalsAgent
        registry[("insurance", "AcquisitionAgent")] = AcquisitionAgent
    except ImportError as e:
        logger.warning("No se pudo cargar agentes de insurance: %s", e)

    try:
        from app.agents.healthcare.receptionist import ReceptionistAgent
        from app.agents.healthcare.reminder import ReminderAgent
        from app.agents.healthcare.followup import FollowUpAgent
        registry[("healthcare", "ReceptionistAgent")] = ReceptionistAgent
        registry[("healthcare", "ReminderAgent")] = ReminderAgent
        registry[("healthcare", "FollowUpAgent")] = FollowUpAgent
    except ImportError as e:
        logger.warning("No se pudo cargar agentes de healthcare: %s", e)

    try:
        from app.agents.realestate.qualifier import QualifierAgent
        from app.agents.realestate.matcher import MatcherAgent
        from app.agents.realestate.visit_scheduler import VisitSchedulerAgent
        registry[("realestate", "QualifierAgent")] = QualifierAgent
        registry[("realestate", "MatcherAgent")] = MatcherAgent
        registry[("realestate", "VisitSchedulerAgent")] = VisitSchedulerAgent
    except ImportError as e:
        logger.warning("No se pudo cargar agentes de realestate: %s", e)

    try:
        from app.agents.education.admissions import AdmissionsAgent
        from app.agents.education.payments import PaymentsAgent
        from app.agents.education.academic import AcademicAgent
        registry[("education", "AdmissionsAgent")] = AdmissionsAgent
        registry[("education", "PaymentsAgent")] = PaymentsAgent
        registry[("education", "AcademicAgent")] = AcademicAgent
    except ImportError as e:
        logger.warning("No se pudo cargar agentes de education: %s", e)

    return registry


# Default agent por industria (cuando el orchestrator no puede clasificar)
DEFAULT_AGENT: dict[str, str] = {
    "insurance": "AcquisitionAgent",
    "healthcare": "ReceptionistAgent",
    "realestate": "QualifierAgent",
    "education": "AdmissionsAgent",
}


def _get_config_for_agent(tenant: Any, agent_name: str) -> dict:
    """Extrae la config del tenant para el agente indicado."""
    industry = getattr(tenant, "industry", "healthcare")
    ind_str = industry.value if hasattr(industry, "value") else str(industry)

    # Intentar leer desde agent_config del tenant
    raw_config = getattr(tenant, "agent_config", None) or {}
    agent_config = raw_config.get(agent_name, {})

    # Completar con template base si no hay config específica
    if not agent_config.get("system_prompt"):
        try:
            from app.industry_templates import get_agent_configs
            templates = get_agent_configs(ind_str)
            if templates:
                agent_config.setdefault("system_prompt", templates[0].get("system_prompt", ""))
        except Exception:
            pass

    agent_config.setdefault("model", "gpt-4o")
    agent_config.setdefault("temperature", 0.7)
    return agent_config


def _instantiate_agent(
    industry: str,
    agent_name: str,
    tenant_id: str,
    tenant: Any,
    registry: dict,
) -> BaseAgent | None:
    """Instancia el agente por nombre desde el registro."""
    key = (industry, agent_name)
    agent_cls = registry.get(key)
    if not agent_cls:
        logger.warning("Agente '%s' para industria '%s' no encontrado en registro", agent_name, industry)
        return None

    config = _get_config_for_agent(tenant, agent_name)
    return agent_cls(tenant_id=tenant_id, config=config)


# ─── Función principal de routing ────────────────────────────────────────────

async def route_message(ctx: AgentContext) -> AgentResponse:
    """
    Función principal. Decide qué agente maneja el mensaje y lo ejecuta.
    """
    from app.core.redis import cache_get

    industry = ctx.industry
    tenant_id = ctx.tenant_id
    registry = _build_registry()

    # 1. ¿Hay un agente activo con estado pendiente en Redis?
    state_key = f"agent:state:{tenant_id}:{ctx.conversation_id}"
    existing_state: dict | None = await cache_get(state_key)

    if existing_state:
        agent_name = existing_state.get("agent_name", "")
        if agent_name:
            agent = _instantiate_agent(industry, agent_name, tenant_id, ctx.tenant, registry)
            if agent:
                logger.info("router: continuando con agente '%s' (estado Redis)", agent_name)
                return await agent.handle(ctx)

    # 2. Sin estado activo → clasificar intención con el Orchestrator
    try:
        from app.agents.orchestrator import OrchestratorAgent
        from app.industry_templates import get_agent_configs
        templates = get_agent_configs(industry)
        orch_config = {"system_prompt": "", "model": "gpt-4o", "temperature": 0}
        orchestrator = OrchestratorAgent(tenant_id=tenant_id, config=orch_config)
        agent_name = await orchestrator.classify(ctx)
    except Exception as e:
        logger.warning("Orchestrator falló, usando agente default: %s", e)
        agent_name = DEFAULT_AGENT.get(industry, "")

    if not agent_name:
        agent_name = DEFAULT_AGENT.get(industry, "")

    # 3. Instanciar el agente elegido
    agent = _instantiate_agent(industry, agent_name, tenant_id, ctx.tenant, registry)
    if not agent:
        # Fallback: respuesta genérica
        return AgentResponse(
            message=(
                "¡Hola! Gracias por contactarnos. "
                "Un agente humano se va a comunicar con vos pronto. 🙏"
            ),
            agent_name="Router",
        )

    logger.info("router: despachando a '%s' para industria '%s'", agent_name, industry)
    return await agent.handle(ctx)


# ─── Compatibilidad con webhook.py ───────────────────────────────────────────

def get_agent_for_tenant(tenant: Any) -> BaseAgent:
    """
    Retorna un agente de fachada que enruta el mensaje según el flujo completo.
    Compatibilidad con la firma original usada en webhook.py.
    """
    industry = getattr(tenant, "industry", "healthcare")
    ind_str = industry.value if hasattr(industry, "value") else str(industry)
    tenant_id = str(getattr(tenant, "id", ""))

    class _RouterAgent(BaseAgent):
        AGENT_NAME = "RouterAgent"

        async def handle(self, ctx: AgentContext) -> AgentResponse:
            return await route_message(ctx)

        def get_tools(self) -> list:
            return []

    return _RouterAgent(tenant_id=tenant_id, config={"model": "gpt-4o"})
