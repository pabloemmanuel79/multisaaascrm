"""
ClaimsAgent — manejo de siniestros / reclamos de seguros.

Flujo:
  1. Empatía inmediata + verificar si hay heridos → si sí → 911
  2. Recopilar: tipo de siniestro, fecha/hora, descripción, fotos disponibles
  3. Crear Event en DB con tipo "siniestro"
  4. Notificar al ajustador (Timeline + Notification)
  5. Dar número de caso y próximos pasos
"""
from __future__ import annotations

import logging
from datetime import datetime

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de siniestros de una aseguradora paraguaya.
Tu prioridad #1 es la seguridad de las personas involucradas.
Si hay heridos, derivás de inmediato al 911 y a Cruz Roja (021-202-222).
Después, recopilás los datos del siniestro con empatía y profesionalismo.
Usás el voseo paraguayo. Sos calmado, empático y eficiente.
Nunca prometés montos de indemnización antes de la pericia.
"""

EMERGENCY_KEYWORDS = [
    "herido", "heridos", "lastimado", "lesionado", "sangre",
    "inconsciente", "grave", "muerto", "muerta", "fallecido",
    "ambulancia", "urgencia", "urgente",
]

CLAIM_TYPES = {
    "choque": "Accidente de tránsito",
    "robo": "Robo de vehículo",
    "incendio": "Incendio",
    "granizo": "Daño por granizo",
    "inundación": "Daño por inundación",
    "rotura": "Rotura de cristales",
    "otro": "Otro siniestro",
}


def _detect_emergency(text: str) -> bool:
    text = text.lower()
    return any(kw in text for kw in EMERGENCY_KEYWORDS)


def _detect_claim_type(text: str) -> str:
    text = text.lower()
    for kw, label in CLAIM_TYPES.items():
        if kw in text:
            return kw
    return "otro"


class ClaimsAgent(BaseAgent):

    AGENT_NAME = "ClaimsAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()

        # Verificar emergencia en CUALQUIER momento del flujo
        if _detect_emergency(msg) and step == 0:
            state["step"] = 1
            state["data"]["emergency_mentioned"] = True
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=(
                    "🚨 *Ante todo, lo más importante es tu seguridad.*\n\n"
                    "Si hay personas heridas:\n"
                    "• 🚑 *Llamá al 911* (emergencias médicas)\n"
                    "• 🔴 Cruz Roja: *021-202-222*\n\n"
                    "Una vez que estén atendidos, "
                    "contame más sobre lo que ocurrió para abrir el expediente del siniestro."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 0: Primer contacto ───────────────────────────────────────────
        if step == 0:
            claim_type = _detect_claim_type(msg)
            data["claim_type"] = claim_type
            data["initial_description"] = msg
            data["reported_at"] = datetime.utcnow().isoformat()

            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    f"Lamento mucho lo que estás pasando. 😔 "
                    f"Voy a ayudarte a gestionar el siniestro de *{CLAIM_TYPES.get(claim_type, 'tu seguro')}*.\n\n"
                    "Primero: ¿hay personas heridas en este incidente? (respondé *SÍ* o *NO*)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Verificar heridos ─────────────────────────────────────────
        if step == 1 and "injuries_check" not in data:
            msg_lower = msg.lower()
            has_injuries = any(w in msg_lower for w in ["sí", "si", "yes", "hay", "tiene"])
            data["injuries_check"] = has_injuries

            if has_injuries:
                state["step"] = 1
                state["data"] = data
                await self.set_collection_state(ctx, state)
                return AgentResponse(
                    message=(
                        "🚨 *Atención médica primero.*\n\n"
                        "• *911* — Emergencias médicas\n"
                        "• *Cruz Roja: 021-202-222*\n\n"
                        "Cuando todos estén atendidos, volvé a escribirme para continuar "
                        "con el parte de siniestro. Vamos a estar acá. 🙏"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # Sin heridos → continuar con datos del siniestro
            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=(
                    "Qué alivio que no hay heridos. 🙏\n\n"
                    "Necesito algunos datos para el expediente:\n"
                    "¿En qué fecha y hora ocurrió el siniestro? (ej: hoy 14:30)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Fecha y hora ──────────────────────────────────────────────
        if step == 2 and "incident_datetime" not in data:
            data["incident_datetime"] = msg
            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=(
                    "Anotado. ✅\n"
                    "¿Podés describirme brevemente cómo ocurrió el siniestro? "
                    "(ubicación, circunstancias, vehículos o personas involucradas)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Descripción detallada ─────────────────────────────────────
        if step == 3 and "detailed_description" not in data:
            data["detailed_description"] = msg
            state["step"] = 4
            state["data"] = data
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=(
                    "Gracias por la información. 📋\n"
                    "¿Tenés fotos o videos del siniestro que puedas enviar? (respondé *SÍ* o *NO*)\n"
                    "Las imágenes ayudan a agilizar la pericia."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 4: Fotos ─────────────────────────────────────────────────────
        if step == 4:
            msg_lower = msg.lower()
            has_photos = any(w in msg_lower for w in ["sí", "si", "yes", "tengo", "puedo"])
            data["has_photos"] = has_photos

            # Crear evento de siniestro en DB
            case_number = f"SIN-{datetime.utcnow().strftime('%Y%m%d')}-{ctx.contact_id[-4:].upper()}"
            data["case_number"] = case_number

            await self._register_claim(ctx, data, case_number)
            await self.clear_collection_state(ctx)

            photos_msg = (
                "\n📸 Podés enviar las fotos directamente por este chat y las adjuntaremos al expediente."
                if has_photos else
                "\nSi en algún momento conseguís fotos, podés enviarlas por este mismo chat."
            )

            return AgentResponse(
                message=(
                    f"✅ *Siniestro registrado exitosamente.*\n\n"
                    f"📁 Número de expediente: *{case_number}*\n"
                    f"📋 Tipo: {CLAIM_TYPES.get(data.get('claim_type', 'otro'), 'Siniestro')}\n"
                    f"📅 Fecha declarada: {data.get('incident_datetime', '—')}\n"
                    f"{photos_msg}\n\n"
                    "🔔 Un ajustador te va a contactar en las próximas *24 horas hábiles* "
                    "para coordinar la pericia.\n\n"
                    "¿Necesitás algo más?"
                ),
                action="claim_created",
                data={"case_number": case_number},
                agent_name=self.AGENT_NAME,
            )

        # Fallback
        return AgentResponse(
            message="Estoy procesando tu siniestro. ¿Podés contarme más detalles sobre lo ocurrido?",
            agent_name=self.AGENT_NAME,
        )

    async def _register_claim(self, ctx: AgentContext, data: dict, case_number: str) -> None:
        """Registra el siniestro: Timeline + Notification al ajustador."""
        description = (
            f"Siniestro {CLAIM_TYPES.get(data.get('claim_type', 'otro'), '')} "
            f"registrado. Caso: {case_number}. "
            f"Fecha: {data.get('incident_datetime', '—')}."
        )
        await self.save_to_crm(ctx, "add_timeline", {}, description)

        # Actualizar contacto con datos del siniestro
        if ctx.db:
            try:
                from app.services.contact_service import update_contact
                from app.schemas.contact import ContactUpdate
                custom = dict(getattr(ctx.contact, "custom_fields", {}) or {})
                custom["ultimo_siniestro"] = case_number
                schema = ContactUpdate(custom_fields=custom)
                await update_contact(ctx.db, ctx.contact, schema)
                await ctx.db.flush()
            except Exception as e:
                logger.warning("No se pudo actualizar contacto en claim: %s", e)

    def get_tools(self) -> list:
        return []
