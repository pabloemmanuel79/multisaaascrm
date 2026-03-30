"""
Orchestrator — clasifica la intención del mensaje y decide qué agente usar.

Estrategia de clasificación (en orden de preferencia):
  1. Keyword fast-path por industria (sin LLM, O(1))
  2. LLM con GPT-4o para casos ambiguos

Retorna el nombre de la clase del agente a usar (ej. "QuoterAgent").
"""
from __future__ import annotations

import logging
import re

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)


# ─── Reglas de clasificación por industria ───────────────────────────────────

ROUTING_RULES: dict[str, dict[str, list[str]]] = {
    "insurance": {
        "QuoterAgent": [
            "cotizar", "cotización", "cuánto sale", "precio", "cuánto cuesta",
            "seguro de auto", "seguro de vida", "seguro de hogar", "seguro de salud",
            "quiero un seguro", "necesito cotizar", "cobertura", "prima",
        ],
        "ClaimsAgent": [
            "siniestro", "accidente", "choque", "robo", "incendio", "inundación",
            "reclamo", "daño", "pérdida", "denunciar", "ocurrió", "pasó",
            "me robaron", "tuve un accidente", "choqué",
        ],
        "RenewalsAgent": [
            "renovar", "renovación", "vence", "vencimiento", "próxima fecha",
            "cuándo vence", "mi póliza", "mi seguro vence", "actualizar póliza",
        ],
        "AcquisitionAgent": [
            "información", "info", "qué ofrecen", "cómo funciona",
            "me interesa", "quiero saber", "nueva póliza", "contratar",
            "soy nuevo", "primera vez", "hola", "buenos días", "buenas tardes",
        ],
    },
    "healthcare": {
        "ReceptionistAgent": [
            "turno", "cita", "consulta", "agendar", "reservar", "doctor",
            "médico", "especialista", "pediatra", "cardiólogo", "próximo turno",
            "quiero un turno", "necesito atención", "cuándo atiende",
        ],
        "ReminderAgent": [
            "recordatorio", "recordar", "confirmar turno", "mi turno",
            "cuándo es mi turno", "tengo turno", "mañana tengo",
        ],
        "FollowUpAgent": [
            "seguimiento", "cómo estás", "post-consulta", "medicación",
            "medicamento", "pastilla", "resultado", "análisis", "cómo me fue",
            "ya fui al médico", "tuve la consulta",
        ],
    },
    "realestate": {
        "QualifierAgent": [
            "busco", "necesito", "quiero comprar", "quiero alquilar",
            "busco casa", "busco departamento", "busco propiedad",
            "presupuesto", "cuánto sale", "precio", "hola", "información",
        ],
        "MatcherAgent": [
            "opciones", "propiedades disponibles", "qué tienen",
            "mostrar", "ver propiedades", "ver opciones", "listar",
            "tienen algo en", "hay algo en",
        ],
        "VisitSchedulerAgent": [
            "visita", "visitar", "ver la propiedad", "ir a ver",
            "cuándo puedo ir", "agendar visita", "quiero visitar",
            "me interesa ver", "puedo ir a ver",
        ],
    },
    "education": {
        "AdmissionsAgent": [
            "inscripción", "inscribirme", "matrícula", "carrera", "estudiar",
            "qué carreras", "oferta académica", "cuánto cuesta la carrera",
            "quiero estudiar", "empezar", "información sobre carreras",
            "hola", "buenos días",
        ],
        "PaymentsAgent": [
            "cuota", "pago", "debo", "deuda", "atraso", "vencimiento de cuota",
            "cuánto debo", "fecha de pago", "cómo pago", "pagar",
            "plan de pago", "refinanciar",
        ],
        "AcademicAgent": [
            "horario", "materia", "profesor", "docente", "contenido",
            "programa", "plan de estudios", "calendario", "examen",
            "fecha de examen", "nota", "calificación", "aprobé",
        ],
    },
}


def _keyword_classify(message: str, industry: str) -> str | None:
    """Fast-path: busca keywords en el mensaje. Retorna agent_name o None."""
    rules = ROUTING_RULES.get(industry, {})
    text = message.lower()
    # Normalizar tildes básicas
    text = (text
            .replace("á", "a").replace("é", "e").replace("í", "i")
            .replace("ó", "o").replace("ú", "u").replace("ñ", "n"))

    for agent_name, keywords in rules.items():
        for kw in keywords:
            kw_norm = (kw
                       .replace("á", "a").replace("é", "e").replace("í", "i")
                       .replace("ó", "o").replace("ú", "u").replace("ñ", "n"))
            # Búsqueda de palabra completa o substring
            if re.search(r'\b' + re.escape(kw_norm) + r'\b', text):
                return agent_name
    return None


# ─── OrchestratorAgent ───────────────────────────────────────────────────────

class OrchestratorAgent(BaseAgent):
    """
    Agente clasificador de intenciones.
    No conversa con el usuario — solo decide qué agente activar.
    """

    AGENT_NAME = "OrchestratorAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        agent_name = await self.classify(ctx)
        return AgentResponse(
            message="",
            agent_name=agent_name,
            meta={"routed_to": agent_name},
        )

    def get_tools(self) -> list:
        return []

    async def classify(self, ctx: AgentContext) -> str:
        """
        Clasifica la intención y retorna el nombre del agente a usar.
        1. Keyword fast-path
        2. LLM fallback
        """
        industry = ctx.industry

        # 1. Fast-path por keywords
        agent_name = _keyword_classify(ctx.message, industry)
        if agent_name:
            logger.debug("orchestrator: keyword match → %s", agent_name)
            return agent_name

        # 2. LLM fallback
        try:
            agent_name = await self._llm_classify(ctx, industry)
            logger.debug("orchestrator: LLM classify → %s", agent_name)
            return agent_name
        except Exception as e:
            logger.warning("orchestrator: LLM classify falló: %s", e)

        # 3. Default por industria
        from app.agents.router import DEFAULT_AGENT
        return DEFAULT_AGENT.get(industry, "")

    def get_llm(self, temperature: float | None = None):
        """Override: usa gpt-4o-mini para reducir costo — solo clasifica intención."""
        if self._llm is None:
            try:
                from langchain_openai import ChatOpenAI
                from app.core.config import settings
                self._llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0,
                    api_key=settings.OPENAI_API_KEY,
                    timeout=15,
                )
            except ImportError:
                raise RuntimeError("langchain-openai no instalado.")
        return self._llm

    async def _llm_classify(self, ctx: AgentContext, industry: str) -> str:
        """Usa gpt-4o-mini para clasificar el intento (bajo costo, temperatura 0)."""
        agents_desc = {
            "insurance": {
                "QuoterAgent": "El cliente quiere cotizar o preguntar el precio de un seguro",
                "ClaimsAgent": "El cliente reporta un siniestro, accidente o reclamo",
                "RenewalsAgent": "El cliente quiere renovar o consultar el vencimiento de su póliza",
                "AcquisitionAgent": "El cliente es nuevo, saluda o pide información general",
            },
            "healthcare": {
                "ReceptionistAgent": "El paciente quiere agendar un turno o consulta médica",
                "ReminderAgent": "El paciente consulta o quiere confirmar un turno existente",
                "FollowUpAgent": "El paciente hace seguimiento post-consulta o pregunta por medicación",
            },
            "realestate": {
                "QualifierAgent": "El cliente busca propiedades o da información sobre su búsqueda",
                "MatcherAgent": "El cliente quiere ver opciones o propiedades disponibles",
                "VisitSchedulerAgent": "El cliente quiere agendar una visita a una propiedad",
            },
            "education": {
                "AdmissionsAgent": "El prospecto quiere inscribirse o conocer carreras disponibles",
                "PaymentsAgent": "El alumno tiene consultas sobre cuotas, pagos o deudas",
                "AcademicAgent": "El alumno pregunta sobre horarios, materias, exámenes o docentes",
            },
        }

        agents = agents_desc.get(industry, {})
        options_text = "\n".join(f"- {name}: {desc}" for name, desc in agents.items())
        agent_names = list(agents.keys())

        system_prompt = (
            f"Sos un clasificador de intenciones para un CRM de industria: {industry}.\n"
            f"Dado un mensaje de WhatsApp, determiná cuál de estos agentes debe manejarlo:\n"
            f"{options_text}\n\n"
            f"Respondé ÚNICAMENTE con el nombre exacto del agente (sin comillas, sin explicación).\n"
            f"Opciones válidas: {', '.join(agent_names)}"
        )

        result = await self.llm_call(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": ctx.message}],
            ctx=ctx,
        )

        # Extraer nombre del agente de la respuesta
        result = result.strip()
        for name in agent_names:
            if name.lower() in result.lower():
                return name

        return agent_names[0] if agent_names else ""
