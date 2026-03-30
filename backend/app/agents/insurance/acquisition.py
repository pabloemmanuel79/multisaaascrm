"""
AcquisitionAgent — captación de leads de seguros.

Flujo:
  1. Saludo + detectar si ya tiene seguro (poliza_anterior)
  2. Calificar lead: qué tipo de seguro necesita, presupuesto aproximado
  3. Calcular score (0-100) según tipo + urgencia + presupuesto
  4. Crear Contact (si es nuevo) + Deal en etapa "Prospecto"
  5. Si score > 70 → marcar como hot lead, sugerir llamada inmediata
  6. Siempre: ofrecer cotización rápida
"""
from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de captación de una aseguradora paraguaya.
Tu objetivo es calificar a los prospectos, detectar su necesidad y conectarlos
con el cotizador o un asesor humano.
Sos amigable, profesional y no invasivo. No presionás, pero sí mostrás el valor
del seguro con ejemplos concretos. Usás el voseo paraguayo.
"""

INSURANCE_BENEFITS = {
    "auto": (
        "Un seguro de auto te protege ante robos, choques y daños a terceros. "
        "En Paraguay, la mayoría de los accidentes ocurren en zonas urbanas. "
        "¿Sabías que sin seguro podés quedar expuesto a demandas civiles?"
    ),
    "vida": (
        "Un seguro de vida garantiza el bienestar económico de tu familia "
        "en caso de imprevistos. Es una de las decisiones más responsables que podés tomar."
    ),
    "hogar": (
        "El seguro de hogar cubre tu vivienda ante incendios, robos e inundaciones. "
        "Con las tormentas en Paraguay, es más necesario que nunca."
    ),
    "salud": (
        "Un seguro de salud complementario te permite acceder a atención médica "
        "privada sin esperas. Ideal para vos y tu familia."
    ),
}

URGENCY_KEYWORDS = ["urgente", "ya", "hoy", "necesito ya", "lo antes posible", "rápido"]
HIGH_VALUE_KEYWORDS = ["empresa", "flota", "varios", "negocios", "comercial", "ruc"]


def _calculate_score(data: dict) -> int:
    """Score de calificación del lead (0-100)."""
    score = 30  # base

    # Tiene necesidad clara
    if data.get("insurance_type"):
        score += 20

    # No tiene seguro anterior (más urgente)
    if not data.get("has_previous_policy"):
        score += 15

    # Urgencia
    if data.get("is_urgent"):
        score += 20

    # Lead empresarial / alto valor
    if data.get("is_business"):
        score += 15

    return min(score, 100)


class AcquisitionAgent(BaseAgent):

    AGENT_NAME = "AcquisitionAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # Detectar palabras de urgencia y alto valor en cualquier momento
        if any(w in msg_lower for w in URGENCY_KEYWORDS):
            data["is_urgent"] = True
        if any(w in msg_lower for w in HIGH_VALUE_KEYWORDS):
            data["is_business"] = True

        # ── Paso 0: Saludo inicial ────────────────────────────────────────────
        if step == 0:
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            contact_name = getattr(ctx.contact, "full_name", "")
            greeting = f"¡Hola, {contact_name.split()[0]}! 👋 " if contact_name else "¡Hola! 👋 "

            return AgentResponse(
                message=(
                    f"{greeting}Soy el asistente de seguros.\n\n"
                    "¿Qué tipo de seguro estás buscando?\n"
                    "• 🚗 *Auto*\n"
                    "• ❤️ *Vida*\n"
                    "• 🏠 *Hogar*\n"
                    "• 🏥 *Salud*\n\n"
                    "También podés contarme directamente qué necesitás proteger."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Detectar tipo de seguro ───────────────────────────────────
        if step == 1:
            from app.agents.insurance.quoter import _normalize_type
            ins_type = _normalize_type(msg)

            if ins_type:
                data["insurance_type"] = ins_type

                # Verificar si tiene póliza anterior
                has_previous = any(w in msg_lower for w in ["tengo", "ya tengo", "actual", "vence"])
                data["has_previous_policy"] = has_previous

                state["step"] = 2
                state["data"] = data
                await self.set_collection_state(ctx, state)

                benefit = INSURANCE_BENEFITS.get(ins_type, "")
                return AgentResponse(
                    message=(
                        f"Excelente elección. 👍\n\n"
                        f"_{benefit}_\n\n"
                        f"¿Actualmente tenés algún seguro de {ins_type}? (SÍ / NO)"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            # No se detectó tipo → pedir aclaración
            return AgentResponse(
                message=(
                    "No pude identificar el tipo de seguro. "
                    "¿Podés elegir una opción?\n\n"
                    "• Auto  • Vida  • Hogar  • Salud"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: ¿Tiene póliza anterior? ──────────────────────────────────
        if step == 2 and "previous_policy_confirmed" not in data:
            has_previous = any(w in msg_lower for w in ["sí", "si", "yes", "tengo"])
            data["has_previous_policy"] = has_previous
            data["previous_policy_confirmed"] = True

            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)

            if has_previous:
                return AgentResponse(
                    message=(
                        "Entendido. ¿Con qué aseguradora tenés actualmente y cuándo vence? "
                        "Podemos revisar si podemos mejorar tu cobertura o precio. 💡"
                    ),
                    agent_name=self.AGENT_NAME,
                )
            return AgentResponse(
                message=(
                    "Perfecto, ¡es el momento ideal para empezar a protegerte!\n\n"
                    "Para darte la mejor cotización, ¿cuántos años tenés? "
                    "(si es seguro de auto, también necesito el año del vehículo)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Datos adicionales + crear Deal ────────────────────────────
        if step == 3:
            data["additional_info"] = msg

            # Calcular score
            score = _calculate_score(data)
            data["lead_score"] = score

            # Crear/actualizar Deal en CRM
            ins_type = data.get("insurance_type", "seguro")
            deal_result = await self.save_to_crm(
                ctx,
                "create_deal",
                {
                    "title": f"Lead Seguro {ins_type.capitalize()} — {getattr(ctx.contact, 'full_name', '')}",
                    "stage": "Prospecto",
                    "custom_fields": {
                        "tipo_seguro": ins_type,
                        "poliza_anterior": data.get("has_previous_policy", False),
                        "lead_score": score,
                    },
                },
                f"Lead calificado: tipo={ins_type}, score={score}",
            )

            await self.clear_collection_state(ctx)

            if score >= 70:
                # Hot lead → sugerir acción inmediata
                return AgentResponse(
                    message=(
                        f"¡Genial! Tengo toda la información que necesito. 🎯\n\n"
                        f"Basado en tu perfil, tenemos opciones *muy competitivas* "
                        f"para seguro de {ins_type}.\n\n"
                        "Un asesor especializado va a contactarte en los próximos *30 minutos* "
                        "para prepararte una cotización personalizada.\n\n"
                        "¿Hay algún horario que te quede mejor para recibir la llamada?"
                    ),
                    action="deal_created",
                    data={"score": score, "hot_lead": True},
                    agent_name=self.AGENT_NAME,
                )

            # Lead estándar → derivar a cotizador
            return AgentResponse(
                message=(
                    "¡Gracias por la información! 😊\n\n"
                    "Voy a prepararte una cotización personalizada ahora mismo. "
                    "¿Querés que calculemos la prima?\n\n"
                    "Respondé *SÍ* y te la muestro en segundos. 🚀"
                ),
                handoff_to="QuoterAgent",
                action="deal_created",
                data={"score": score},
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="Contame qué tipo de seguro necesitás y te ayudo. 😊",
            agent_name=self.AGENT_NAME,
        )

    def get_tools(self) -> list:
        return []
