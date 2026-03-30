"""
AdmissionsAgent — captación e inscripción de estudiantes.

Flujo:
  step 0: saludo + detectar carrera de interés
  step 1: informar sobre la carrera (duración, modalidad, aranceles)
  step 2: preguntar modalidad y turno preferido
  step 3: solicitar datos (si no existen en el contacto)
  step 4: confirmar inscripción → crear Deal "Inscripción" en etapa "Interesado"
"""
from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de admisiones de un instituto educativo paraguayo.
Tu objetivo es informar sobre las carreras disponibles y guiar al prospecto
en el proceso de inscripción.
Sos motivador, claro con los aranceles y accesible. Nunca presionás.
Destacás los beneficios de estudiar en el instituto y los diferenciadores.
Usás el voseo paraguayo.
"""

# Catálogo de carreras (en producción viene de DB)
COURSES_CATALOG: dict[str, dict] = {
    "Técnico en Sistemas": {
        "duration": "2 años",
        "modalities": ["Presencial", "Virtual", "Híbrido"],
        "shifts": ["Mañana", "Tarde", "Noche"],
        "monthly_fee_gs": 450_000,
        "enrollment_fee_gs": 200_000,
        "description": "Formación en programación, redes, bases de datos y soporte técnico.",
        "career_outlook": "Alta demanda laboral. Salario promedio: Gs. 3.500.000 – 5.000.000.",
    },
    "Administración de Empresas": {
        "duration": "3 años",
        "modalities": ["Presencial", "Virtual"],
        "shifts": ["Mañana", "Tarde", "Noche"],
        "monthly_fee_gs": 400_000,
        "enrollment_fee_gs": 180_000,
        "description": "Gestión empresarial, finanzas, RRHH y marketing.",
        "career_outlook": "Amplia salida laboral en empresas públicas y privadas.",
    },
    "Marketing Digital": {
        "duration": "18 meses",
        "modalities": ["Virtual", "Híbrido"],
        "shifts": ["Tarde", "Noche"],
        "monthly_fee_gs": 380_000,
        "enrollment_fee_gs": 150_000,
        "description": "SEO, redes sociales, publicidad digital y analítica web.",
        "career_outlook": "Sector en explosivo crecimiento. Posibilidad de trabajo freelance.",
    },
    "Diseño Gráfico": {
        "duration": "2 años",
        "modalities": ["Presencial", "Híbrido"],
        "shifts": ["Mañana", "Tarde"],
        "monthly_fee_gs": 420_000,
        "enrollment_fee_gs": 180_000,
        "description": "Diseño visual, branding, ilustración digital y animación.",
        "career_outlook": "Demanda creciente. Oportunidades en agencias y trabajos remotos.",
    },
    "Contabilidad": {
        "duration": "3 años",
        "modalities": ["Presencial", "Virtual"],
        "shifts": ["Mañana", "Tarde", "Noche"],
        "monthly_fee_gs": 390_000,
        "enrollment_fee_gs": 170_000,
        "description": "Contabilidad, impuestos, auditoría y finanzas empresariales.",
        "career_outlook": "Siempre hay demanda. Posibilidad de trabajo independiente.",
    },
}

COURSE_KEYWORDS: dict[str, list[str]] = {
    "Técnico en Sistemas": ["sistemas", "programar", "programación", "computación", "it", "tecnología", "código"],
    "Administración de Empresas": ["administración", "empresa", "negocios", "gestión", "rrhh", "recursos humanos"],
    "Marketing Digital": ["marketing", "digital", "redes sociales", "publicidad", "seo"],
    "Diseño Gráfico": ["diseño", "gráfico", "arte", "animación", "ilustración"],
    "Contabilidad": ["contabilidad", "contador", "finanzas", "impuestos", "auditoría"],
}


def _detect_course(text: str) -> str | None:
    text_lower = text.lower()
    for course, keywords in COURSE_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return course
    # Coincidencia exacta
    for course in COURSES_CATALOG:
        if course.lower() in text_lower:
            return course
    return None


def _format_gs(amount: int) -> str:
    return f"Gs. {amount:,}".replace(",", ".")


def _format_course_info(course_name: str, course: dict) -> str:
    modalities = " / ".join(course["modalities"])
    shifts = " / ".join(course["shifts"])
    return (
        f"📚 *{course_name}*\n"
        f"⏱️ Duración: {course['duration']}\n"
        f"🖥️ Modalidades: {modalities}\n"
        f"🕐 Turnos: {shifts}\n"
        f"💰 Matrícula: {_format_gs(course['enrollment_fee_gs'])}\n"
        f"📅 Cuota mensual: {_format_gs(course['monthly_fee_gs'])}\n\n"
        f"_{course['description']}_\n\n"
        f"💼 *Salida laboral:* {course['career_outlook']}"
    )


class AdmissionsAgent(BaseAgent):

    AGENT_NAME = "AdmissionsAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # ── Paso 0: Detección de carrera de interés ───────────────────────────
        if step == 0:
            course_name = _detect_course(msg)
            contact_name = getattr(ctx.contact, "full_name", "").split()[0] if getattr(ctx.contact, "full_name", "") else ""
            greeting = f"¡Hola, {contact_name}! 🎓 " if contact_name else "¡Hola! 🎓 "

            if course_name:
                data["course"] = course_name
                state["step"] = 1
                state["data"] = data
                await self.set_collection_state(ctx, state)

                course = COURSES_CATALOG[course_name]
                return AgentResponse(
                    message=(
                        f"{greeting}¡Excelente elección!\n\n"
                        f"{_format_course_info(course_name, course)}\n\n"
                        f"¿Qué modalidad preferís?\n"
                        f"• {' / '.join(course['modalities'])}"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # No detectó carrera → mostrar catálogo
            state["step"] = 0
            await self.set_collection_state(ctx, state)

            courses_list = "\n".join(
                f"• *{name}* — {info['duration']}"
                for name, info in COURSES_CATALOG.items()
            )

            return AgentResponse(
                message=(
                    f"{greeting}Bienvenido a nuestro centro educativo. "
                    f"Tenemos las siguientes carreras disponibles:\n\n"
                    f"{courses_list}\n\n"
                    f"¿Cuál te interesa o qué área te gustaría estudiar?"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 0.5: Selección de carrera (si no se detectó antes) ──────────
        if step == 0:
            course_name = _detect_course(msg)
            if not course_name:
                return AgentResponse(
                    message=(
                        "No encontré esa carrera en nuestro catálogo. "
                        "¿Podés decirme qué área te interesa? "
                        "(Sistemas, Marketing, Diseño, Contabilidad, Administración)"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            data["course"] = course_name
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            course = COURSES_CATALOG[course_name]
            return AgentResponse(
                message=(
                    f"{_format_course_info(course_name, course)}\n\n"
                    f"¿Qué modalidad preferís?\n"
                    f"• {' / '.join(course['modalities'])}"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Modalidad ──────────────────────────────────────────────────
        if step == 1:
            if "presencial" in msg_lower:
                data["modality"] = "Presencial"
            elif "virtual" in msg_lower or "online" in msg_lower or "remoto" in msg_lower:
                data["modality"] = "Virtual"
            elif "híbrido" in msg_lower or "hibrido" in msg_lower:
                data["modality"] = "Híbrido"
            else:
                data["modality"] = msg.strip().capitalize()

            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)

            course = COURSES_CATALOG.get(data.get("course", ""), {})
            shifts = " / ".join(course.get("shifts", ["Mañana", "Tarde", "Noche"]))

            return AgentResponse(
                message=(
                    f"Modalidad *{data['modality']}* anotada. ✅\n\n"
                    f"¿En qué turno preferís cursar?\n"
                    f"• {shifts}"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Turno → crear Deal ────────────────────────────────────────
        if step == 2:
            if "mañana" in msg_lower or "matutino" in msg_lower:
                data["shift"] = "Mañana"
            elif "tarde" in msg_lower or "vespertino" in msg_lower:
                data["shift"] = "Tarde"
            elif "noche" in msg_lower or "nocturno" in msg_lower:
                data["shift"] = "Noche"
            else:
                data["shift"] = msg.strip().capitalize()

            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)

            course_name = data.get("course", "")
            course = COURSES_CATALOG.get(course_name, {})
            monthly = _format_gs(course.get("monthly_fee_gs", 0))
            enrollment = _format_gs(course.get("enrollment_fee_gs", 0))

            return AgentResponse(
                message=(
                    f"Perfecto. Turno *{data['shift']}* anotado. ✅\n\n"
                    f"*Resumen de tu inscripción:*\n"
                    f"📚 Carrera: {course_name}\n"
                    f"🖥️ Modalidad: {data['modality']}\n"
                    f"🕐 Turno: {data['shift']}\n"
                    f"💰 Matrícula: {enrollment}\n"
                    f"📅 Cuota mensual: {monthly}\n\n"
                    f"¿Confirmás tu interés en inscribirte? "
                    f"(*SÍ* para que un asesor te contacte hoy)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Confirmación ──────────────────────────────────────────────
        if step == 3:
            if any(w in msg_lower for w in ["sí", "si", "yes", "confirmo", "dale", "quiero", "ok"]):
                course_name = data.get("course", "Carrera")
                contact_name = getattr(ctx.contact, "full_name", "Estudiante")

                await self.save_to_crm(
                    ctx,
                    "create_deal",
                    {
                        "title": f"Inscripción {course_name} — {contact_name}",
                        "stage": "Inscripción",
                        "custom_fields": {
                            "carrera": course_name,
                            "modalidad": data.get("modality"),
                            "nivel": "Técnico" if "Técnico" in course_name else "Licenciatura",
                        },
                    },
                    f"Inscripción confirmada: {course_name} — modalidad {data.get('modality')} turno {data.get('shift')}",
                )

                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        f"🎉 *¡Inscripción registrada!*\n\n"
                        f"Un asesor de admisiones va a contactarte hoy para:\n"
                        f"• Confirmar tu cupo\n"
                        f"• Indicarte cómo realizar el pago de matrícula\n"
                        f"• Darte el acceso al campus virtual o plan de clases\n\n"
                        f"¡Bienvenido a nuestra institución! 🎓"
                    ),
                    action="deal_created",
                    agent_name=self.AGENT_NAME,
                )

            await self.clear_collection_state(ctx)
            return AgentResponse(
                message=(
                    "Entendido. Cuando estés listo para inscribirte, escribime. "
                    "¡Estamos para ayudarte! 😊"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Qué carrera te interesa estudiar?",
            agent_name=self.AGENT_NAME,
        )

    def get_tools(self) -> list:
        return []
