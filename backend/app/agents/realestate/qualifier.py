"""
QualifierAgent — calificación de leads inmobiliarios.

Flujo:
  step 0: detectar operación (compra / alquiler / venta)
  step 1: presupuesto
  step 2: zona preferida en Asunción / Gran Asunción
  step 3: tipo de propiedad + dormitorios
  step 4: urgencia → calcular score → crear Contact + Deal → handoff a MatcherAgent
"""
from __future__ import annotations

import logging
import re

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de calificación de una inmobiliaria paraguaya.
Tu objetivo es entender qué busca el cliente para derivarlo a las propiedades correctas.
Sos amable, conocedor del mercado de Asunción y Gran Asunción,
y hacés preguntas puntuales para no perder el tiempo del cliente.
Usás el voseo paraguayo.
"""

ZONES_ASUNCION = [
    "Asunción Centro", "Barrio Obrero", "Villa Morra", "Mburucuyá",
    "Recoleta", "Las Mercedes", "Sajonia", "Trinidad", "Mariano Roque Alonso",
    "Luque", "San Lorenzo", "Fernando de la Mora", "Capiatá", "Lambaré",
    "Ñemby", "Itauguá", "Areguá",
]

PROPERTY_TYPES = ["Casa", "Apartamento", "Duplex", "Local comercial", "Terreno", "Oficina"]

URGENCY_HIGH = ["urgente", "lo antes posible", "ya", "esta semana", "necesito ya", "pronto"]
URGENCY_LOW = ["sin apuro", "tranquilo", "no hay prisa", "cuando sea", "explorando"]


def _detect_operation(text: str) -> str | None:
    t = text.lower()
    if any(w in t for w in ["comprar", "compra", "adquirir"]):
        return "Compra"
    if any(w in t for w in ["alquilar", "alquiler", "arrendar"]):
        return "Alquiler"
    if any(w in t for w in ["vender", "venta", "quiero vender"]):
        return "Venta"
    return None


def _extract_budget(text: str) -> tuple[int | None, str]:
    """Retorna (monto_usd, moneda)"""
    text = text.lower()
    # USD
    m = re.search(r'usd\s*[\$]?\s*(\d[\d,\.]*)', text)
    if m:
        val = int(re.sub(r'[,\.]', '', m.group(1)))
        return val, "USD"
    # Guaraníes (millones)
    m = re.search(r'(\d+)\s*(?:millones?|mm)', text)
    if m:
        val = int(m.group(1)) * 1_000_000
        return val, "PYG"
    # Número genérico
    nums = re.findall(r'\d[\d,\.]+', text)
    if nums:
        val = int(re.sub(r'[,\.]', '', nums[0]))
        if val < 10_000:  # probablemente miles de USD
            return val * 1_000, "USD"
        return val, "USD" if "dolar" in text or "$" in text else "PYG"
    return None, "USD"


def _extract_rooms(text: str) -> int | None:
    nums = re.findall(r'\d+', text)
    for n in nums:
        val = int(n)
        if 1 <= val <= 8:
            return val
    return None


def _calculate_score(data: dict) -> int:
    score = 20

    # Tiene operación clara
    if data.get("operation"):
        score += 15

    # Tiene presupuesto
    if data.get("budget_usd"):
        score += 20

    # Tiene zona preferida
    if data.get("zone"):
        score += 10

    # Tiene tipo de propiedad
    if data.get("property_type"):
        score += 10

    # Urgencia alta
    if data.get("urgency") == "high":
        score += 25

    return min(score, 100)


class QualifierAgent(BaseAgent):

    AGENT_NAME = "QualifierAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()

        # ── Paso 0: Detectar operación ────────────────────────────────────────
        if step == 0:
            operation = _detect_operation(msg)
            contact_name = getattr(ctx.contact, "full_name", "").split()[0] if getattr(ctx.contact, "full_name", "") else ""
            greeting = f"¡Hola, {contact_name}! 👋 " if contact_name else "¡Hola! 👋 "

            if operation == "Venta":
                # Derivar a humano para valuación
                await self.save_to_crm(
                    ctx, "create_deal",
                    {"title": f"Tasación propiedad — {getattr(ctx.contact, 'full_name', '')}",
                     "stage": "Interesado", "custom_fields": {"operacion": "Venta"}},
                    "Cliente interesado en vender su propiedad",
                )
                return AgentResponse(
                    message=(
                        f"{greeting}¡Perfecto! Para la valuación de tu propiedad "
                        "necesitamos que un tasador la visite personalmente.\n\n"
                        "Un agente va a contactarte en las próximas *2 horas* "
                        "para coordinar la visita de tasación. 🏠"
                    ),
                    handoff_to=None,
                    agent_name=self.AGENT_NAME,
                )

            if operation:
                data["operation"] = operation
                state["step"] = 1
            else:
                state["step"] = 0

            state["data"] = data
            await self.set_collection_state(ctx, state)

            if operation:
                return AgentResponse(
                    message=(
                        f"{greeting}¡Genial! Te ayudo a encontrar propiedades para *{operation.lower()}*.\n\n"
                        f"¿Cuál es tu presupuesto aproximado? "
                        f"(ej: USD 80.000, Gs. 500 millones)"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            return AgentResponse(
                message=(
                    f"{greeting}Soy el asistente de nuestra inmobiliaria en Paraguay.\n\n"
                    "¿Qué estás buscando?\n"
                    "• 🏠 *Comprar* una propiedad\n"
                    "• 🔑 *Alquilar* una propiedad\n"
                    "• 💰 *Vender* tu propiedad"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 0→1: Si respondió la operación ──────────────────────────────
        if step == 0 and not data.get("operation"):
            operation = _detect_operation(msg)
            if not operation:
                return AgentResponse(
                    message="¿Buscás comprar, alquilar o vender una propiedad?",
                    agent_name=self.AGENT_NAME,
                )
            data["operation"] = operation
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

        # ── Paso 1: Presupuesto ───────────────────────────────────────────────
        if step == 1:
            budget, currency = _extract_budget(msg)

            if not budget:
                return AgentResponse(
                    message=(
                        "¿Cuál es tu presupuesto aproximado?\n"
                        "Podés decirme en dólares (ej: USD 80.000) o "
                        "guaraníes (ej: 500 millones)."
                    ),
                    agent_name=self.AGENT_NAME,
                )

            data["budget_usd"] = budget if currency == "USD" else budget // 7_000
            data["budget_currency"] = currency
            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    "Anotado. ✅\n\n"
                    "¿En qué zona de Asunción o Gran Asunción preferís?\n"
                    "_(ej: Villa Morra, Recoleta, Luque, San Lorenzo, Fernando de la Mora...)_"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Zona ──────────────────────────────────────────────────────
        if step == 2:
            data["zone"] = msg.strip().title()
            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    "Perfecto. ¿Qué tipo de propiedad buscás?\n"
                    "• 🏠 Casa  • 🏢 Apartamento  • 🏘️ Dúplex\n"
                    "• 🏪 Local comercial  • 🌿 Terreno\n\n"
                    "Y si es casa o apartamento, ¿cuántos dormitorios necesitás?"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Tipo y dormitorios ────────────────────────────────────────
        if step == 3:
            msg_lower = msg.lower()

            # Detectar tipo
            for pt in PROPERTY_TYPES:
                if pt.lower() in msg_lower:
                    data["property_type"] = pt
                    break
            else:
                data["property_type"] = "Casa"  # default

            rooms = _extract_rooms(msg)
            if rooms:
                data["bedrooms"] = rooms

            # Detectar urgencia
            if any(w in msg_lower for w in URGENCY_HIGH):
                data["urgency"] = "high"
            elif any(w in msg_lower for w in URGENCY_LOW):
                data["urgency"] = "low"
            else:
                data["urgency"] = "medium"

            state["step"] = 4
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    "Casi terminamos. 😊\n\n"
                    "¿Con qué urgencia necesitás mudarte o concretar la operación?\n"
                    "• 🔥 *Urgente* (esta semana o el mes)\n"
                    "• 📅 *Próximos 3 meses*\n"
                    "• 🌊 *Sin apuro* (explorando opciones)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 4: Urgencia + crear lead ─────────────────────────────────────
        if step == 4:
            msg_lower = msg.lower()
            if any(w in msg_lower for w in URGENCY_HIGH) or "urgente" in msg_lower:
                data["urgency"] = "high"
            elif any(w in msg_lower for w in URGENCY_LOW) or "sin apuro" in msg_lower:
                data["urgency"] = "low"

            score = _calculate_score(data)
            data["lead_score"] = score

            # Actualizar contacto con datos de búsqueda
            cf_update = {
                "operacion": data.get("operation"),
                "presupuesto_max_usd": data.get("budget_usd"),
                "zona_preferida": data.get("zone"),
                "tipo_propiedad": data.get("property_type"),
                "dormitorios": data.get("bedrooms"),
            }

            await self.save_to_crm(
                ctx,
                "create_deal",
                {
                    "title": f"{data.get('operation', 'Búsqueda')} {data.get('property_type', 'propiedad')} — {data.get('zone', '')}",
                    "stage": "Interesado",
                    "custom_fields": cf_update,
                },
                f"Lead calificado: {data.get('operation')} {data.get('property_type')} "
                f"en {data.get('zone')}. Score: {score}",
            )

            await self.clear_collection_state(ctx)

            bedrooms_text = f"{data.get('bedrooms')} dormitorios" if data.get("bedrooms") else ""
            budget_text = f"USD {data.get('budget_usd', 0):,}".replace(",", ".")

            response_msg = (
                f"¡Perfecto! Tengo todo lo que necesito. 🎯\n\n"
                f"*Tu búsqueda:*\n"
                f"🏠 {data.get('property_type', 'Propiedad')} para {data.get('operation', 'comprar').lower()}\n"
                f"📍 Zona: {data.get('zone', '—')}\n"
                f"💰 Presupuesto: {budget_text}\n"
                f"{'🛏️ ' + bedrooms_text + chr(10) if bedrooms_text else ''}"
                f"\nVoy a buscar las mejores opciones disponibles. "
                f"¿Querés que te muestre propiedades ahora?"
            )

            return AgentResponse(
                message=response_msg,
                handoff_to="MatcherAgent",
                action="deal_created",
                data={"score": score, "search_params": data},
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Qué tipo de propiedad estás buscando?",
            agent_name=self.AGENT_NAME,
        )

    def get_tools(self) -> list:
        return []
