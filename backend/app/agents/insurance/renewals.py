"""
RenewalsAgent — gestión de renovaciones de pólizas.

Flujo:
  1. Verificar si el contacto tiene pólizas próximas a vencer (vía LLM + contexto)
  2. Presentar información de renovación con urgencia escalada según días restantes:
     - 60 días: aviso preventivo
     - 30 días: recordatorio
     -  7 días: urgente
     -  1 día : crítico
  3. Si el cliente confirma → mover deal a "Póliza activa" + Timeline
  4. Si el cliente necesita cambios → handoff a QuoterAgent
"""
from __future__ import annotations

import logging
from datetime import datetime

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de renovaciones de una aseguradora paraguaya.
Tu objetivo es ayudar a los asegurados a renovar sus pólizas antes de que venzan.
Sos proactivo, claro sobre fechas y consecuencias de no renovar.
Usás el voseo paraguayo. Si el cliente quiere cambiar coberturas, derivás al cotizador.
"""


def _urgency_level(days_remaining: int) -> str:
    if days_remaining <= 1:
        return "critico"
    if days_remaining <= 7:
        return "urgente"
    if days_remaining <= 30:
        return "importante"
    return "preventivo"


def _urgency_message(days: int, policy_type: str, policy_number: str) -> str:
    level = _urgency_level(days)

    if level == "critico":
        return (
            f"🚨 *¡ATENCIÓN URGENTE!*\n\n"
            f"Tu póliza de {policy_type} *N° {policy_number}* vence *MAÑANA*.\n\n"
            f"Si no renovás hoy, quedás *sin cobertura* a partir de mañana.\n\n"
            f"¿Confirmamos la renovación ahora? Respondé *SÍ* para proceder."
        )
    if level == "urgente":
        return (
            f"⚠️ *Renovación urgente*\n\n"
            f"Tu póliza de {policy_type} *N° {policy_number}* vence en *{days} días*.\n\n"
            f"Para evitar quedarte sin cobertura, necesitamos renovar esta semana.\n\n"
            f"¿Querés confirmar la renovación? Respondé *SÍ* o escribime si tenés preguntas."
        )
    if level == "importante":
        return (
            f"📋 *Recordatorio de renovación*\n\n"
            f"Tu póliza de {policy_type} *N° {policy_number}* vence en *{days} días*.\n\n"
            f"Tenemos tiempo suficiente para renovarla sin inconvenientes.\n"
            f"¿Confirmamos la renovación con las mismas condiciones? (SÍ / NO / Quiero ver cambios)"
        )
    return (
        f"📢 *Aviso de renovación anticipada*\n\n"
        f"Tu póliza de {policy_type} *N° {policy_number}* vence en *{days} días*.\n\n"
        f"Te avisamos con anticipación para que tengas tiempo de revisar tu cobertura.\n"
        f"¿Querés mantener las mismas condiciones o revisar opciones?\n\n"
        f"Respondé *MANTENER* o *REVISAR*."
    )


class RenewalsAgent(BaseAgent):

    AGENT_NAME = "RenewalsAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip().lower()

        # ── Paso 0: Buscar póliza del contacto ───────────────────────────────
        if step == 0:
            policy_info = await self._get_active_policy(ctx)

            if not policy_info:
                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message=(
                        "No encontré pólizas activas asociadas a tu cuenta.\n\n"
                        "¿Querés cotizar un seguro nuevo? Escribime qué tipo de seguro necesitás "
                        "y te preparo una cotización. 😊"
                    ),
                    handoff_to="QuoterAgent",
                    agent_name=self.AGENT_NAME,
                )

            data["policy"] = policy_info
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            days = policy_info.get("days_remaining", 30)
            policy_type = policy_info.get("type", "seguro")
            policy_number = policy_info.get("number", "—")

            await self.save_to_crm(
                ctx, "add_timeline", {},
                f"Notificación de renovación enviada. Días restantes: {days}"
            )

            return AgentResponse(
                message=_urgency_message(days, policy_type, policy_number),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Respuesta del cliente ─────────────────────────────────────
        if step == 1:
            policy_info = data.get("policy", {})

            # Cliente quiere cambios → handoff a QuoterAgent
            if any(w in msg for w in ["cambiar", "revisar", "cambios", "diferente", "otra opción"]):
                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message=(
                        "Entendido. Te paso con nuestro cotizador para revisar opciones "
                        "de cobertura. Un momento... 🔄"
                    ),
                    handoff_to="QuoterAgent",
                    agent_name=self.AGENT_NAME,
                )

            # Cliente confirma renovación
            if any(w in msg for w in ["sí", "si", "yes", "confirmo", "mantener", "dale", "ok", "adelante"]):
                return await self._process_renewal(ctx, policy_info)

            # Cliente rechaza
            if any(w in msg for w in ["no", "cancelar", "no quiero"]):
                days = policy_info.get("days_remaining", 30)
                await self.clear_collection_state(ctx)

                if days <= 7:
                    return AgentResponse(
                        message=(
                            f"⚠️ Recordá que tu póliza vence en *{days} días*.\n"
                            "Si cambiás de opinión, escribime y procesamos la renovación de inmediato. "
                            "Queremos que siempre estés cubierto. 🙏"
                        ),
                        agent_name=self.AGENT_NAME,
                    )
                return AgentResponse(
                    message=(
                        "Anotado. Volvé a escribirme cuando estés listo para renovar. "
                        "Tenés tiempo todavía. 😊"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # Respuesta no reconocida
            return AgentResponse(
                message=(
                    "¿Querés renovar tu póliza con las mismas condiciones?\n"
                    "• Respondé *SÍ* para confirmar\n"
                    "• Respondé *REVISAR* para ver cambios de cobertura\n"
                    "• Respondé *NO* si por ahora no querés renovar"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿En qué puedo ayudarte con tu póliza?",
            agent_name=self.AGENT_NAME,
        )

    async def _get_active_policy(self, ctx: AgentContext) -> dict | None:
        """
        Busca el deal activo más reciente del contacto.
        Retorna dict con {number, type, days_remaining} o None.
        """
        if not ctx.db:
            # Demo: retornar datos ficticios
            return {
                "number": f"POL-{ctx.contact_id[-6:].upper()}",
                "type": "Auto",
                "days_remaining": 28,
                "amount": 420_000,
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

            # Calcular días restantes basado en close_date
            days_remaining = 30  # default
            if deal.close_date:
                delta = deal.close_date - datetime.utcnow().date()
                days_remaining = max(0, delta.days)

            cf = deal.custom_fields or {}
            return {
                "number": f"POL-{str(deal.id)[-6:].upper()}",
                "type": cf.get("tipo_seguro", "Seguro"),
                "days_remaining": days_remaining,
                "amount": float(deal.amount or 0),
                "deal_id": str(deal.id),
            }
        except Exception as e:
            logger.warning("No se pudo obtener póliza activa: %s", e)
            return None

    async def _process_renewal(self, ctx: AgentContext, policy_info: dict) -> AgentResponse:
        """Procesa la renovación: actualiza deal + timeline."""
        deal_id = policy_info.get("deal_id")

        if deal_id:
            await self.save_to_crm(
                ctx, "update_deal_stage",
                {"deal_id": deal_id, "stage": "Póliza activa"},
                "Póliza renovada por el asegurado vía WhatsApp",
            )

        await self.save_to_crm(
            ctx, "add_timeline", {},
            f"Renovación de póliza {policy_info.get('number', '')} confirmada. "
            f"Tipo: {policy_info.get('type', '')}."
        )

        await self.clear_collection_state(ctx)

        return AgentResponse(
            message=(
                f"✅ *¡Renovación confirmada!*\n\n"
                f"📋 Póliza: *{policy_info.get('number', '—')}*\n"
                f"🔒 Tipo: {policy_info.get('type', '—')}\n\n"
                "En las próximas *24 horas* recibirás la documentación actualizada "
                "de tu póliza renovada por correo electrónico.\n\n"
                "¡Gracias por confiar en nosotros! 😊"
            ),
            action="deal_updated",
            agent_name=self.AGENT_NAME,
        )

    def get_tools(self) -> list:
        return []
