"""
AcademicAgent — consultas académicas de alumnos activos.

Responsabilidades:
  - Responder preguntas sobre horarios, materias, docentes
  - Informar sobre el calendario académico
  - Consultas sobre exámenes y evaluaciones
  - Escalado a humano para situaciones complejas (apelaciones, equivalencias)

Usa el LLM con base de conocimiento estática (en producción: RAG sobre documentos).
"""
from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el asistente académico de un instituto educativo paraguayo.
Respondés consultas de alumnos sobre horarios, materias, docentes,
calendarios académicos y evaluaciones.
Sos preciso, claro y siempre citás las fuentes de información
(manual del alumno, calendario académico, etc.).
Si no conocés la respuesta exacta, derivás al área académica.
Usás el voseo paraguayo.
"""

# Base de conocimiento estática (en producción: RAG sobre documentos PDF)
KNOWLEDGE_BASE = {
    "horarios": {
        "turno_manana": "Las clases de mañana son de lunes a viernes de 7:30 a 12:00.",
        "turno_tarde": "Las clases de tarde son de lunes a viernes de 13:00 a 17:30.",
        "turno_noche": "Las clases de noche son de lunes a viernes de 18:00 a 22:00.",
        "sabado": "Los sábados hay clases de recuperación de 8:00 a 12:00 (opcional).",
    },
    "examenes": {
        "parcial": "Los exámenes parciales son en la 8va semana del semestre.",
        "final": "Los exámenes finales son en las últimas 2 semanas del semestre.",
        "recuperatorio": "Los recuperatorios son la semana siguiente a los finales.",
        "aprobacion": "Se necesita 60% de asistencia y nota mínima de 6 para aprobar.",
    },
    "calendario": {
        "inicio_primer_semestre": "El primer semestre inicia el 3 de marzo.",
        "fin_primer_semestre": "El primer semestre finaliza el 30 de julio.",
        "inicio_segundo_semestre": "El segundo semestre inicia el 11 de agosto.",
        "fin_segundo_semestre": "El segundo semestre finaliza el 28 de noviembre.",
        "vacaciones": "Vacaciones de invierno: del 1 al 10 de julio.",
    },
    "matricula": {
        "proceso": "La matrícula se realiza online a través del portal del alumno o presencialmente en secretaría.",
        "plazo": "El plazo de matrícula es hasta la 2da semana de clases.",
        "requisitos": "Necesitás: fotocopia de CI, certificado del año anterior y comprobante de pago de matrícula.",
    },
    "portal": {
        "acceso": "El portal del alumno está disponible en portal.instituto.edu.py",
        "notas": "Las notas se publican en el portal dentro de los 5 días hábiles después del examen.",
        "certificados": "Los certificados se solicitan por el portal con 3 días hábiles de anticipación.",
    },
}

TOPIC_KEYWORDS = {
    "horarios": ["horario", "hora", "cuándo", "clase", "turno", "días", "día"],
    "examenes": ["examen", "parcial", "final", "recuperatorio", "nota", "aprobar", "calificación"],
    "calendario": ["calendario", "inicio", "fin", "semestre", "vacaciones", "fecha"],
    "matricula": ["matrícula", "inscripción", "renovar", "requisitos"],
    "portal": ["portal", "plataforma", "online", "notas", "certificado", "acceso"],
}

ESCALATION_KEYWORDS = [
    "apelación", "recurso", "equivalencia", "reválida", "beca", "excepción",
    "reclamo", "queja", "director", "coordinador",
]


def _detect_topic(text: str) -> str | None:
    text_lower = text.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return topic
    return None


def _search_knowledge(topic: str, query: str) -> str | None:
    """Busca en la base de conocimiento."""
    topic_data = KNOWLEDGE_BASE.get(topic, {})
    query_lower = query.lower()

    # Buscar la entrada más relevante
    best_match = None
    for key, value in topic_data.items():
        if any(kw in query_lower for kw in key.split("_")):
            best_match = value
            break

    # Si no hay match específico, devolver toda la info del topic
    if not best_match and topic_data:
        best_match = "\n".join(f"• {v}" for v in topic_data.values())

    return best_match


class AcademicAgent(BaseAgent):

    AGENT_NAME = "AcademicAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # Detectar si necesita escalado humano
        if any(kw in msg_lower for kw in ESCALATION_KEYWORDS):
            await self.save_to_crm(
                ctx, "add_timeline", {},
                f"Consulta académica que requiere atención humana: {msg[:100]}"
            )
            return AgentResponse(
                message=(
                    "Esa consulta requiere la atención del área académica directamente. 📋\n\n"
                    "Para esto podés:\n"
                    "• 📧 Enviar un correo a *academica@instituto.edu.py*\n"
                    "• 🏫 Acercarte a secretaría (Lunes a Viernes 8:00-17:00)\n"
                    "• 📞 Llamar al *021-XXX-XXXX* int. 2\n\n"
                    "¿Hay algo más en lo que pueda ayudarte?"
                ),
                handoff_to=None,
                agent_name=self.AGENT_NAME,
            )

        # Detectar tema
        topic = _detect_topic(msg)

        if topic:
            # Buscar en base de conocimiento
            answer = _search_knowledge(topic, msg)

            if answer:
                await self.save_to_crm(
                    ctx, "add_timeline", {},
                    f"Consulta académica sobre {topic} respondida automáticamente."
                )
                return AgentResponse(
                    message=(
                        f"📚 *Información sobre {topic.replace('_', ' ').capitalize()}:*\n\n"
                        f"{answer}\n\n"
                        f"¿Necesitás más información sobre algún otro tema?"
                    ),
                    agent_name=self.AGENT_NAME,
                )

        # Para consultas complejas o no clasificadas → usar LLM
        try:
            history = await self.get_recent_history(ctx, limit=5)
            system = self.get_system_prompt(ctx)

            # Agregar contexto de la knowledge base al prompt
            kb_context = "\n\n".join(
                f"=== {topic.upper()} ===\n" +
                "\n".join(f"• {v}" for v in data.values())
                for topic, data in KNOWLEDGE_BASE.items()
            )
            full_system = (
                f"{system}\n\n"
                f"=== BASE DE CONOCIMIENTO ===\n{kb_context}\n\n"
                "Usá esta información para responder. "
                "Si la pregunta está fuera de la base de conocimiento, "
                "decí que no tenés esa información disponible y sugerí contactar a secretaría."
            )

            messages = history + [{"role": "user", "content": msg}]
            answer = await self.llm_call(full_system, messages, ctx)

            await self.save_to_crm(
                ctx, "add_timeline", {},
                f"Consulta académica respondida con LLM: {msg[:80]}"
            )

            return AgentResponse(
                message=answer,
                agent_name=self.AGENT_NAME,
            )

        except Exception as e:
            logger.warning("LLM falló en AcademicAgent: %s", e)
            return AgentResponse(
                message=(
                    "No pude encontrar esa información en este momento.\n\n"
                    "Por favor contactá al área académica:\n"
                    "📧 academica@instituto.edu.py\n"
                    "🏫 Secretaría: Lunes a Viernes 8:00-17:00"
                ),
                agent_name=self.AGENT_NAME,
            )

    def get_tools(self) -> list:
        return []
