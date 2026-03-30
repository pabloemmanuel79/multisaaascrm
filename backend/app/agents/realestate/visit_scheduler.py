"""
VisitSchedulerAgent — agendamiento de visitas a propiedades.

Flujo:
  1. Confirmar qué propiedad quiere visitar
  2. Proponer horarios disponibles (mañana / tarde)
  3. Crear Event "visita" en DB
  4. Enviar confirmación por WhatsApp con dirección
  5. Recordatorio 1 hora antes (scheduleable desde Celery)
  6. Actualizar Deal a etapa "Visita agendada"
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el coordinador de visitas de una inmobiliaria paraguaya.
Tu objetivo es agendar visitas a propiedades de forma rápida y confirmada.
Sos puntual, claro con horarios y recordás lo que el cliente necesita traer.
Usás el voseo paraguayo. Si el cliente quiere ver otra propiedad, derivás al matcher.
"""

AVAILABLE_SLOTS = {
    "mañana": ["09:00", "10:00", "11:00"],
    "tarde": ["14:00", "15:00", "16:00", "17:00"],
}


def _detect_shift(text: str) -> str | None:
    t = text.lower()
    if "mañana" in t or "am" in t or "matutino" in t:
        return "mañana"
    if "tarde" in t or "pm" in t or "vespertino" in t:
        return "tarde"
    return None


def _extract_date(text: str) -> str:
    today = datetime.utcnow()
    t = text.lower()
    if "mañana" in t:
        return (today + timedelta(days=1)).strftime("%d/%m/%Y")
    if "pasado mañana" in t:
        return (today + timedelta(days=2)).strftime("%d/%m/%Y")

    match = re.search(r'\b(\d{1,2})[/\-](\d{1,2})\b', text)
    if match:
        return f"{match.group(1).zfill(2)}/{match.group(2).zfill(2)}/{today.year}"

    months = {
        "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
        "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
        "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
    }
    for month_name, month_num in months.items():
        m = re.search(rf'\b(\d{{1,2}})\s+de\s+{month_name}\b', t)
        if m:
            return f"{m.group(1).zfill(2)}/{month_num}/{today.year}"

    # Default: mañana
    return (today + timedelta(days=1)).strftime("%d/%m/%Y")


class VisitSchedulerAgent(BaseAgent):

    AGENT_NAME = "VisitSchedulerAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # ── Paso 0: Confirmar propiedad ───────────────────────────────────────
        if step == 0:
            # Obtener propiedad del estado del Matcher si existe
            property_info = data.get("selected_property") or await self._get_property_from_state(ctx)

            if not property_info:
                state["step"] = 0
                state["data"] = data
                await self.set_collection_state(ctx, state)
                return AgentResponse(
                    message=(
                        "¿Qué propiedad querés visitar? "
                        "Podés decirme la dirección o el tipo de propiedad que te interesa."
                    ),
                    agent_name=self.AGENT_NAME,
                )

            data["property"] = property_info
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            prop_name = f"{property_info.get('type', 'Propiedad')} en {property_info.get('zone', '—')}"

            return AgentResponse(
                message=(
                    f"¡Genial! Vamos a coordinar la visita a:\n\n"
                    f"🏠 *{prop_name}*\n\n"
                    f"¿Cuándo preferís ir?\n"
                    f"• 🌅 *Mañana por la mañana* (9:00 - 11:00)\n"
                    f"• ☀️ *Mañana por la tarde* (14:00 - 17:00)\n"
                    f"• 📅 O decime una fecha específica"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Fecha y horario ───────────────────────────────────────────
        if step == 1:
            shift = _detect_shift(msg)
            date_str = _extract_date(msg)

            slots = AVAILABLE_SLOTS.get(shift or "mañana", ["10:00"])
            time_str = slots[0]

            data["visit_date"] = date_str
            data["visit_time"] = time_str
            data["visit_shift"] = shift or "mañana"
            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)

            prop = data.get("property", {})
            prop_name = f"{prop.get('type', 'Propiedad')} en {prop.get('zone', '—')}"

            return AgentResponse(
                message=(
                    f"Tengo disponible:\n\n"
                    f"🏠 *{prop_name}*\n"
                    f"📅 *Fecha:* {date_str}\n"
                    f"⏰ *Hora:* {time_str}\n\n"
                    f"¿Confirmamos la visita? (SÍ / NO)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Confirmación ──────────────────────────────────────────────
        if step == 2:
            if any(w in msg_lower for w in ["sí", "si", "yes", "confirmo", "dale", "ok"]):
                prop = data.get("property", {})
                await self._create_visit_event(ctx, data, prop)
                await self.clear_collection_state(ctx)

                prop_name = f"{prop.get('type', 'Propiedad')} en {prop.get('zone', '—')}"
                address = prop.get("address", prop.get("zone", "coordinar con asesor"))

                return AgentResponse(
                    message=(
                        f"✅ *¡Visita agendada!*\n\n"
                        f"🏠 {prop_name}\n"
                        f"📅 {data.get('visit_date')} a las {data.get('visit_time')}\n"
                        f"📍 Dirección: {address}\n\n"
                        f"🔔 Te vamos a enviar un recordatorio *1 hora antes*.\n\n"
                        f"*Para la visita tené disponible:*\n"
                        f"• Documento de identidad\n"
                        f"• Comprobante de ingresos (si es para compra)\n\n"
                        f"¡Nos vemos pronto! 😊"
                    ),
                    action="visit_scheduled",
                    agent_name=self.AGENT_NAME,
                )

            await self.clear_collection_state(ctx)
            return AgentResponse(
                message=(
                    "Cancelé la reserva. Cuando quieras coordinar la visita, escribime. 😊"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Querés agendar una visita a alguna propiedad?",
            agent_name=self.AGENT_NAME,
        )

    async def send_visit_reminder(
        self, ctx: AgentContext, visit_data: dict
    ) -> AgentResponse:
        """Recordatorio proactivo 1 hora antes de la visita."""
        prop = visit_data.get("property", {})
        prop_name = f"{prop.get('type', 'Propiedad')} en {prop.get('zone', '—')}"

        return AgentResponse(
            message=(
                f"⏰ *Recordatorio de visita*\n\n"
                f"En *1 hora* tenés la visita a:\n"
                f"🏠 {prop_name}\n"
                f"📅 {visit_data.get('visit_date')} a las {visit_data.get('visit_time')}\n\n"
                f"¿Confirmás tu asistencia? (*SÍ* / *NO puedo ir*)"
            ),
            agent_name=self.AGENT_NAME,
        )

    async def _get_property_from_state(self, ctx: AgentContext) -> dict | None:
        """Intenta recuperar la propiedad seleccionada del estado del Matcher."""
        from app.core.redis import cache_get
        matcher_key = f"agent:state:{ctx.tenant_id}:{ctx.conversation_id}"
        state = await cache_get(matcher_key)
        if state and state.get("agent_name") == "MatcherAgent":
            return state.get("data", {}).get("selected_property")
        return None

    async def _create_visit_event(
        self, ctx: AgentContext, data: dict, prop: dict
    ) -> None:
        """Crea el Event de visita en DB y actualiza el Deal."""
        if ctx.db:
            try:
                import uuid as uuid_module
                from app.models import Event, EventType, EntityType

                event = Event(
                    id=uuid_module.uuid4(),
                    tenant_id=uuid_module.UUID(ctx.tenant_id),
                    entity_type=EntityType.contact,
                    entity_id=uuid_module.UUID(ctx.contact_id),
                    event_type=EventType.visit,
                    title=f"Visita: {prop.get('type', 'Propiedad')} en {prop.get('zone', '—')}",
                    description=(
                        f"Visita agendada para {data.get('visit_date')} "
                        f"a las {data.get('visit_time')}. "
                        f"Propiedad ID: {prop.get('id', '—')}"
                    ),
                    metadata={
                        "property_id": prop.get("id"),
                        "visit_date": data.get("visit_date"),
                        "visit_time": data.get("visit_time"),
                    },
                )
                ctx.db.add(event)
                await ctx.db.flush()
            except Exception as e:
                logger.warning("No se pudo crear Event de visita: %s", e)

        # Actualizar Deal a "Visita agendada"
        await self._update_deal_to_visit_stage(ctx)

        await self.save_to_crm(
            ctx, "add_timeline", {},
            f"Visita agendada: {prop.get('type', 'propiedad')} en {prop.get('zone', '—')} "
            f"— {data.get('visit_date')} {data.get('visit_time')}",
        )

    async def _update_deal_to_visit_stage(self, ctx: AgentContext) -> None:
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
                    {"deal_id": str(deal.id), "stage": "Visita agendada"},
                    "Visita a propiedad coordinada",
                )
        except Exception as e:
            logger.warning("Error actualizando deal a visita: %s", e)

    def get_tools(self) -> list:
        return []
