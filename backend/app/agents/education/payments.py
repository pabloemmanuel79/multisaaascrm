"""
PaymentsAgent — gestión de cuotas y pagos educativos.

Flujo:
  1. Detectar si el alumno consulta por deuda, vencimiento o plan de pago
  2. Buscar estado de cuenta del alumno (deal activo → cuotas)
  3. Informar monto adeudado y fecha de vencimiento
  4. Si está atrasado: ofrecer plan de pago o recordatorio
  5. Actualizar Timeline con la gestión realizada
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de pagos de un instituto educativo paraguayo.
Tu objetivo es informar sobre el estado de cuenta de los alumnos,
recordar fechas de vencimiento y ayudar a gestionar atrasos.
Sos amable pero firme, y siempre ofrecés soluciones antes de sanciones.
Usás el voseo paraguayo. Nunca prometés descuentos sin autorización del director.
"""

# Días de gracia antes de considerar moroso
GRACE_DAYS = 5


def _format_gs(amount: int) -> str:
    return f"Gs. {amount:,}".replace(",", ".")


def _days_overdue(due_date_str: str) -> int:
    """Retorna días de atraso (negativo si no venció)."""
    try:
        due = datetime.strptime(due_date_str, "%d/%m/%Y")
        delta = (datetime.utcnow() - due).days
        return delta
    except Exception:
        return 0


class PaymentsAgent(BaseAgent):

    AGENT_NAME = "PaymentsAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # ── Paso 0: Obtener estado de cuenta ──────────────────────────────────
        if step == 0:
            account_info = await self._get_account_status(ctx)

            if not account_info:
                return AgentResponse(
                    message=(
                        "No encontré información de pagos asociada a tu cuenta.\n\n"
                        "Si sos alumno activo y tenés problemas para acceder a tu estado de cuenta, "
                        "escribinos al correo administrativo o acercate a secretaría."
                    ),
                    agent_name=self.AGENT_NAME,
                )

            data["account"] = account_info
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return self._format_account_response(account_info, ctx)

        # ── Paso 1: Manejo de respuesta del alumno ────────────────────────────
        if step == 1:
            account_info = data.get("account", {})

            # Quiere plan de pago
            if any(w in msg_lower for w in ["plan", "cuotas", "financiar", "dividir", "pagar en"]):
                return await self._offer_payment_plan(ctx, account_info)

            # Quiere pagar ahora
            if any(w in msg_lower for w in ["pagar", "cómo pago", "dónde pago", "link de pago"]):
                await self.save_to_crm(
                    ctx, "add_timeline", {},
                    f"Alumno consultó cómo realizar el pago. Deuda: {_format_gs(account_info.get('overdue_amount', 0))}"
                )
                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        "Podés realizar el pago por los siguientes medios:\n\n"
                        "🏦 *Transferencia bancaria:*\n"
                        "Banco Continental — Cta. Cte. 123456789\n"
                        "Titular: Instituto Educativo\n\n"
                        "💳 *Tarjeta (presencial):*\n"
                        "Pasá por secretaría de Lunes a Viernes 8:00-17:00\n\n"
                        "📱 *Bancard:*\n"
                        "Desde tu app bancaria buscando nuestro RUC\n\n"
                        "¡Una vez realizado el pago, envianos el comprobante por este mismo chat! 📸"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # Quiere más información sobre la deuda
            if any(w in msg_lower for w in ["detalle", "qué meses", "cuántos meses", "total"]):
                months = account_info.get("overdue_months", 1)
                monthly = account_info.get("monthly_fee", 400_000)
                total = months * monthly

                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message=(
                        f"*Detalle de deuda:*\n\n"
                        f"📅 Cuotas adeudadas: *{months}*\n"
                        f"💰 Cuota mensual: {_format_gs(monthly)}\n"
                        f"━━━━━━━━━━━━━━━\n"
                        f"💳 Total a pagar: *{_format_gs(total)}*\n\n"
                        f"¿Querés ver opciones de plan de pago? Respondé *PLAN*."
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # Comprobante de pago enviado
            if any(w in msg_lower for w in ["comprobante", "pagué", "ya pagué", "pago realizado"]):
                await self.save_to_crm(
                    ctx, "add_timeline", {},
                    "Alumno notificó haber realizado el pago. Pendiente verificación."
                )
                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message=(
                        "¡Gracias por notificarnos! 😊\n\n"
                        "El área de cobranzas va a verificar el pago en las próximas *2 horas hábiles* "
                        "y te vamos a confirmar la acreditación.\n\n"
                        "Si enviaste el comprobante, podés adjuntarlo directamente a este chat."
                    ),
                    action="payment_notified",
                    agent_name=self.AGENT_NAME,
                )

            # Genérico
            overdue = account_info.get("overdue_amount", 0)
            if overdue > 0:
                return AgentResponse(
                    message=(
                        f"Tenés un saldo pendiente de *{_format_gs(overdue)}*.\n\n"
                        "¿Cómo puedo ayudarte?\n"
                        "• *PAGAR* — Ver cómo realizar el pago\n"
                        "• *PLAN* — Solicitar plan de pago\n"
                        "• *DETALLE* — Ver detalle de la deuda"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            await self.clear_collection_state(ctx)
            return AgentResponse(
                message="¿En qué más te puedo ayudar con respecto a tus pagos?",
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Tenés consultas sobre tus cuotas o pagos?",
            agent_name=self.AGENT_NAME,
        )

    def _format_account_response(self, account_info: dict, ctx: AgentContext) -> AgentResponse:
        """Formatea la respuesta según el estado de cuenta."""
        contact_name = getattr(ctx.contact, "full_name", "Alumno").split()[0]
        overdue_amount = account_info.get("overdue_amount", 0)
        next_due_date = account_info.get("next_due_date", "—")
        next_amount = account_info.get("next_amount", 0)
        overdue_days = account_info.get("overdue_days", 0)

        if overdue_amount > 0:
            urgency = "🚨" if overdue_days > 30 else "⚠️"
            return AgentResponse(
                message=(
                    f"Hola, {contact_name}. Te informamos sobre tu estado de cuenta:\n\n"
                    f"{urgency} *Cuotas atrasadas: {_format_gs(overdue_amount)}*\n"
                    f"📅 Días de atraso: {overdue_days}\n\n"
                    f"Para mantener tu continuidad académica, te pedimos regularizar "
                    f"el pago lo antes posible.\n\n"
                    f"¿Cómo podemos ayudarte?\n"
                    f"• *PAGAR* — Medios de pago disponibles\n"
                    f"• *PLAN* — Solicitar plan de pago\n"
                    f"• *DETALLE* — Ver desglose de la deuda"
                ),
                agent_name=self.AGENT_NAME,
            )

        # Al día
        return AgentResponse(
            message=(
                f"¡Hola, {contact_name}! Tu cuenta está al día. ✅\n\n"
                f"📅 Próxima cuota: *{next_due_date}*\n"
                f"💰 Monto: *{_format_gs(next_amount)}*\n\n"
                f"¿Querés información sobre los medios de pago disponibles?"
            ),
            agent_name=self.AGENT_NAME,
        )

    async def _offer_payment_plan(self, ctx: AgentContext, account_info: dict) -> AgentResponse:
        """Ofrece un plan de pago para la deuda."""
        overdue = account_info.get("overdue_amount", 0)

        if overdue == 0:
            await self.clear_collection_state(ctx)
            return AgentResponse(
                message="No tenés deuda pendiente para financiar. ✅",
                agent_name=self.AGENT_NAME,
            )

        # Opciones de plan
        option_2 = overdue // 2
        option_3 = overdue // 3

        await self.save_to_crm(
            ctx, "add_timeline", {},
            f"Alumno solicitó plan de pago para deuda de {_format_gs(overdue)}"
        )
        await self.clear_collection_state(ctx)

        return AgentResponse(
            message=(
                f"*Opciones de plan de pago para {_format_gs(overdue)}:*\n\n"
                f"📅 *2 cuotas:* {_format_gs(option_2)} x mes\n"
                f"📅 *3 cuotas:* {_format_gs(option_3)} x mes\n\n"
                f"⚠️ *Nota:* El plan de pago requiere aprobación de dirección. "
                f"Un asesor te contactará en las próximas *2 horas hábiles* para confirmar.\n\n"
                f"¿Querés solicitar el plan? Respondé *SÍ* o *NO*."
            ),
            agent_name=self.AGENT_NAME,
        )

    async def _get_account_status(self, ctx: AgentContext) -> dict | None:
        """Obtiene el estado de cuenta del alumno desde DB o demo data."""
        if not ctx.db:
            # Demo: simular atraso de 1 cuota
            today = datetime.utcnow()
            due_date = (today - timedelta(days=15)).strftime("%d/%m/%Y")
            return {
                "overdue_amount": 400_000,
                "overdue_months": 1,
                "monthly_fee": 400_000,
                "overdue_days": 15,
                "next_due_date": (today + timedelta(days=15)).strftime("%d/%m/%Y"),
                "next_amount": 400_000,
                "course": "Técnico en Sistemas",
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
            # En producción, aquí se calcularía la deuda real
            today = datetime.utcnow()
            return {
                "overdue_amount": int(deal.amount or 0),
                "overdue_months": 1,
                "monthly_fee": int(deal.amount or 400_000),
                "overdue_days": 0,
                "next_due_date": (today + timedelta(days=15)).strftime("%d/%m/%Y"),
                "next_amount": int(deal.amount or 400_000),
                "course": cf.get("carrera", "Carrera"),
                "deal_id": str(deal.id),
            }
        except Exception as e:
            logger.warning("Error obteniendo estado de cuenta: %s", e)
            return None

    def get_tools(self) -> list:
        return []
