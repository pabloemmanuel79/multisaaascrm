"""
FollowUpAgent — seguimiento post-consulta médica.

Flujo:
  1. Chequeo de bienestar: ¿Cómo te sentís después de la consulta?
  2. Verificar adherencia a medicación indicada
  3. Recordar próxima consulta o estudios
  4. Si refiere síntomas de alarma → derivar a médico
  5. Actualizar Deal a etapa "Seguimiento"
"""
from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el sistema de seguimiento post-consulta de una clínica médica paraguaya.
Tu objetivo es verificar cómo sigue el paciente después de su consulta,
recordarle sus indicaciones médicas y detectar señales de alarma.
Sos empático, calmado y siempre aclarás que no hacés diagnósticos.
Si el paciente describe síntomas graves, lo derivás al médico de guardia.
Usás el voseo paraguayo.
"""

ALARM_SYMPTOMS = [
    "peor", "muy mal", "fiebre alta", "dolor insoportable", "no puedo respirar",
    "sangre", "desmayo", "inconsciente", "emergencia", "urgente",
]

WELLBEING_POSITIVE = [
    "bien", "mejor", "excelente", "genial", "buenísimo", "recuperando",
    "mejoré", "ya estoy bien", "bárbaro",
]

MEDICATION_KEYWORDS = [
    "pastilla", "medicamento", "medicación", "remedio", "antibiótico",
    "tratamiento", "dosis", "tomo",
]


class FollowUpAgent(BaseAgent):

    AGENT_NAME = "FollowUpAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # Detectar síntomas de alarma en cualquier momento
        if any(sym in msg_lower for sym in ALARM_SYMPTOMS):
            await self.save_to_crm(
                ctx, "add_timeline", {},
                f"Paciente reportó síntoma de alarma en seguimiento: {msg[:100]}"
            )
            return AgentResponse(
                message=(
                    "⚠️ Lo que me contás me preocupa.\n\n"
                    "Por favor contactá a tu médico directamente o llamá al *911* si es urgente.\n\n"
                    "¿Querés que te dé el número de contacto del médico tratante?"
                ),
                handoff_to=None,
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 0: Chequeo inicial de bienestar ──────────────────────────────
        if step == 0:
            contact_name = getattr(ctx.contact, "full_name", "").split()[0] if getattr(ctx.contact, "full_name", "") else "Paciente"

            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    f"¡Hola, {contact_name}! 😊 "
                    f"Te escribimos para hacer un seguimiento de tu consulta.\n\n"
                    f"¿Cómo te sentís hoy? ¿Hubo alguna mejoría con el tratamiento indicado?"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Procesar bienestar ────────────────────────────────────────
        if step == 1:
            feeling_positive = any(w in msg_lower for w in WELLBEING_POSITIVE)
            data["wellbeing_report"] = msg
            data["feeling_positive"] = feeling_positive

            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)

            if feeling_positive:
                return AgentResponse(
                    message=(
                        "¡Me alegra mucho escuchar eso! 🎉\n\n"
                        "¿Estás tomando la medicación indicada regularmente?\n"
                        "Es importante completar el tratamiento aunque te sientas bien."
                    ),
                    agent_name=self.AGENT_NAME,
                )
            else:
                return AgentResponse(
                    message=(
                        "Entiendo, gracias por contarme. 🙏\n\n"
                        "¿Podés describir qué síntomas tenés? "
                        "Así puedo orientarte mejor sobre si necesitás volver a consultar."
                    ),
                    agent_name=self.AGENT_NAME,
                )

        # ── Paso 2: Adherencia a medicación ───────────────────────────────────
        if step == 2:
            mentions_medication = any(w in msg_lower for w in MEDICATION_KEYWORDS)
            taking_meds = any(w in msg_lower for w in ["sí", "si", "yes", "tomo", "tomé", "estoy tomando"])

            data["medication_adherence"] = taking_meds
            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)

            if not taking_meds and not mentions_medication:
                return AgentResponse(
                    message=(
                        "Recordá que es muy importante seguir el tratamiento completo "
                        "aunque te sientas mejor. 💊\n\n"
                        "¿Tenés alguna duda sobre cómo tomar la medicación o "
                        "cuántos días más continuar el tratamiento?"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            return AgentResponse(
                message=(
                    "¡Muy bien! 👍 Seguir el tratamiento es clave para una recuperación completa.\n\n"
                    "¿Tenés algún estudio o análisis pendiente indicado por el médico?"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Estudios pendientes / próxima consulta ────────────────────
        if step == 3:
            has_pending = any(w in msg_lower for w in ["sí", "si", "yes", "tengo", "análisis", "estudio"])
            data["pending_studies"] = has_pending

            # Actualizar deal a etapa Seguimiento
            await self._update_followup(ctx, data)
            await self.clear_collection_state(ctx)

            if has_pending:
                return AgentResponse(
                    message=(
                        "¡Importante que hagas esos estudios cuanto antes! 🧪\n\n"
                        "Cuando tengas los resultados, podés agendar un turno de control "
                        "para que el médico los evalúe.\n\n"
                        "¿Querés que te ayude a reservar el turno de control ahora?"
                    ),
                    handoff_to="ReceptionistAgent",
                    agent_name=self.AGENT_NAME,
                )

            return AgentResponse(
                message=(
                    "¡Perfecto! Todo va bien entonces. 😊\n\n"
                    "Recordá que podés contactarnos cuando lo necesites. "
                    "Si aparece algún síntoma nuevo o tenés dudas sobre tu tratamiento, "
                    "escribinos.\n\n"
                    "¡Que te recuperes completamente! 💪"
                ),
                action="followup_completed",
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Cómo te sentís después de tu consulta médica?",
            agent_name=self.AGENT_NAME,
        )

    async def _update_followup(self, ctx: AgentContext, data: dict) -> None:
        """Actualiza el deal a Seguimiento y registra en timeline."""
        # Buscar deal activo del paciente
        if not ctx.db:
            return

        try:
            from sqlalchemy import select
            from app.models import Deal, DealStatus
            import uuid

            result = await ctx.db.execute(
                select(Deal).where(
                    Deal.contact_id == uuid.UUID(ctx.contact_id),
                    Deal.tenant_id == uuid.UUID(ctx.tenant_id),
                    Deal.status == DealStatus.open,
                ).order_by(Deal.created_at.desc()).limit(1)
            )
            deal = result.scalar_one_or_none()

            if deal:
                await self.save_to_crm(
                    ctx, "update_deal_stage",
                    {"deal_id": str(deal.id), "stage": "Seguimiento"},
                    "Seguimiento post-consulta completado",
                )

            await self.save_to_crm(
                ctx, "add_timeline", {},
                f"Seguimiento realizado. Bienestar: {'positivo' if data.get('feeling_positive') else 'en recuperación'}. "
                f"Medicación: {'adherente' if data.get('medication_adherence') else 'a confirmar'}."
            )
        except Exception as e:
            logger.warning("Error actualizando followup: %s", e)

    def get_tools(self) -> list:
        return []
