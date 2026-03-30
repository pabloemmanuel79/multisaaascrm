"""
ReminderAgent — recordatorios de turnos médicos.

Responsabilidades:
  - Responder consultas sobre turnos próximos
  - Confirmar asistencia o registrar cancelación
  - Enviar recordatorios proactivos (llamado desde Celery scheduler)
  - Actualizar estado del Deal según respuesta del paciente
"""
from __future__ import annotations

import logging
from datetime import datetime

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el sistema de recordatorios de turnos de una clínica médica paraguaya.
Tu objetivo es confirmar la asistencia de los pacientes a sus turnos.
Sos amable, breve y eficiente. No hacés diagnósticos.
Si el paciente necesita reprogramar, le ofrecés opciones disponibles.
Usás el voseo paraguayo.
"""


class ReminderAgent(BaseAgent):

    AGENT_NAME = "ReminderAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        """Maneja respuestas de pacientes a recordatorios o consultas de turno."""
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip().lower()

        # ── Paso 0: Consulta inicial ──────────────────────────────────────────
        if step == 0:
            appointment = await self._get_next_appointment(ctx)

            if not appointment:
                return AgentResponse(
                    message=(
                        "No encontré turnos próximos agendados a tu nombre.\n\n"
                        "¿Querés agendar un nuevo turno? Escribime y te ayudo. 😊"
                    ),
                    handoff_to="ReceptionistAgent",
                    agent_name=self.AGENT_NAME,
                )

            data["appointment"] = appointment
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            specialty = appointment.get("specialty", "consulta médica")
            date_str = appointment.get("date", "próximamente")
            time_str = appointment.get("time", "")

            return AgentResponse(
                message=(
                    f"📅 *Tu próximo turno:*\n\n"
                    f"🏥 Especialidad: *{specialty}*\n"
                    f"📆 Fecha: *{date_str}*\n"
                    f"⏰ Hora: *{time_str}*\n\n"
                    f"¿Confirmás tu asistencia?\n"
                    f"• Respondé *CONFIRMO* para asistir\n"
                    f"• Respondé *CANCELO* para cancelar\n"
                    f"• Respondé *CAMBIAR* para reprogramar"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Respuesta a recordatorio ─────────────────────────────────
        if step == 1:
            appointment = data.get("appointment", {})

            if any(w in msg for w in ["confirmo", "confirmar", "sí", "si", "yes", "voy", "asisto"]):
                await self._update_appointment_status(ctx, appointment, "confirmed")
                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        f"✅ *¡Turno confirmado!*\n\n"
                        f"Te esperamos el *{appointment.get('date', '—')}* "
                        f"a las *{appointment.get('time', '—')}*.\n\n"
                        f"*Recordá traer:*\n"
                        f"• Documento de identidad\n"
                        f"• Carnet de obra social (si tenés)\n\n"
                        f"¡Hasta pronto! 😊"
                    ),
                    action="appointment_confirmed",
                    agent_name=self.AGENT_NAME,
                )

            if any(w in msg for w in ["cancelo", "cancelar", "no puedo", "no voy", "no"]):
                await self._update_appointment_status(ctx, appointment, "cancelled")
                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        "Turno cancelado. 😔\n\n"
                        "¿Querés reprogramarlo para otro día? "
                        "Escribime cuando estés disponible y buscamos una nueva fecha."
                    ),
                    action="appointment_cancelled",
                    handoff_to="ReceptionistAgent",
                    agent_name=self.AGENT_NAME,
                )

            if any(w in msg for w in ["cambiar", "reprogramar", "otro día", "otra fecha"]):
                await self._update_appointment_status(ctx, appointment, "rescheduled")
                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        "Claro, vamos a reprogramar tu turno. 📅\n\n"
                        "¿Qué fecha y horario te quedaría mejor?"
                    ),
                    handoff_to="ReceptionistAgent",
                    agent_name=self.AGENT_NAME,
                )

            # Respuesta no reconocida
            return AgentResponse(
                message=(
                    "¿Podés confirmarme si vas a asistir al turno?\n"
                    "• *CONFIRMO* — Voy a ir\n"
                    "• *CANCELO* — No puedo ir\n"
                    "• *CAMBIAR* — Necesito otro día"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Tenés alguna consulta sobre tu turno médico?",
            agent_name=self.AGENT_NAME,
        )

    async def send_proactive_reminder(
        self,
        ctx: AgentContext,
        hours_before: int,
        appointment: dict,
    ) -> AgentResponse:
        """
        Envía un recordatorio proactivo. Llamado desde el scheduler Celery.
        hours_before: 24 (día antes) o 2 (2 horas antes)
        """
        specialty = appointment.get("specialty", "consulta")
        date_str = appointment.get("date", "—")
        time_str = appointment.get("time", "—")

        if hours_before >= 24:
            prefix = "📢 *Recordatorio de turno*\n\nTenés turno *mañana*"
        else:
            prefix = f"⏰ *Recordatorio urgente*\n\nTu turno es *en {hours_before} horas*"

        state = {"step": 1, "data": {"appointment": appointment}}
        await self.set_collection_state(ctx, state)

        return AgentResponse(
            message=(
                f"{prefix}:\n\n"
                f"🏥 *{specialty}*\n"
                f"📆 {date_str} a las {time_str}\n\n"
                f"¿Confirmás tu asistencia? (*CONFIRMO* / *CANCELO* / *CAMBIAR*)"
            ),
            agent_name=self.AGENT_NAME,
        )

    async def _get_next_appointment(self, ctx: AgentContext) -> dict | None:
        """Busca el próximo turno activo del paciente en DB."""
        if not ctx.db:
            # Demo data
            return {
                "specialty": "Cardiología",
                "date": "mañana",
                "time": "10:00",
                "deal_id": None,
            }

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
            if not deal:
                return None

            cf = deal.custom_fields or {}
            return {
                "specialty": cf.get("especialidad", "Consulta"),
                "date": cf.get("fecha_turno", "—"),
                "time": cf.get("hora_turno", "—"),
                "deal_id": str(deal.id),
            }
        except Exception as e:
            logger.warning("Error buscando turno: %s", e)
            return None

    async def _update_appointment_status(
        self, ctx: AgentContext, appointment: dict, status: str
    ) -> None:
        """Actualiza el estado del Deal del turno."""
        deal_id = appointment.get("deal_id")
        stage_map = {
            "confirmed": "Diagnóstico",
            "cancelled": "Consulta",  # vuelve al inicio
            "rescheduled": "Consulta",
        }
        stage = stage_map.get(status, "Consulta")

        if deal_id:
            await self.save_to_crm(
                ctx, "update_deal_stage",
                {"deal_id": deal_id, "stage": stage},
                f"Turno {status} por el paciente vía WhatsApp",
            )

        await self.save_to_crm(
            ctx, "add_timeline", {},
            f"Turno de {appointment.get('specialty', 'consulta')}: "
            f"{status}. Fecha: {appointment.get('date', '—')}",
        )

    def get_tools(self) -> list:
        return []
