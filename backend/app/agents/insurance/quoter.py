"""
QuoterAgent — cotización de seguros.

Flujo (state machine en Redis):
  step 0: presentación → preguntar tipo de seguro
  step 1: tipo recibido → preguntar datos específicos (vehículo / persona)
  step 2: datos recibidos → calcular prima y presentar cotización
  step 3: cliente acepta → crear Deal en CRM + confirmar

Tipos soportados: auto, vida, hogar, salud
"""
from __future__ import annotations

import logging
import re

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el cotizador de seguros de una aseguradora paraguaya.
Tu objetivo es recopilar los datos necesarios para generar una cotización personalizada.
Sos profesional, claro con los números y usás el voseo paraguayo.
NUNCA confirmés precios definitivos antes de tener todos los datos.
Si el cliente pregunta algo fuera del flujo de cotización, respondé brevemente y volvé al flujo.
"""

# Factores de cálculo (valores demo — en producción vendrían de DB/API)
BASE_PREMIUM: dict[str, int] = {
    "auto": 420_000,    # Gs. por año
    "vida": 180_000,
    "hogar": 240_000,
    "salud": 350_000,
}

AGE_FACTOR: dict[str, float] = {"auto": 0.02, "vida": 0.03, "salud": 0.025, "hogar": 0.0}
YEAR_FACTOR = 0.015   # Por año de antigüedad del vehículo


def _normalize_type(text: str) -> str | None:
    text = text.lower()
    if any(w in text for w in ["auto", "carro", "vehículo", "vehiculo", "coche", "moto"]):
        return "auto"
    if any(w in text for w in ["vida", "fallecimiento", "muerte"]):
        return "vida"
    if any(w in text for w in ["hogar", "casa", "vivienda", "propiedad", "inmueble"]):
        return "hogar"
    if any(w in text for w in ["salud", "médico", "medico", "hospital"]):
        return "salud"
    return None


def _extract_number(text: str) -> int | None:
    nums = re.findall(r'\d+', text)
    return int(nums[0]) if nums else None


def _calculate_premium(insurance_type: str, data: dict) -> int:
    base = BASE_PREMIUM.get(insurance_type, 300_000)
    age = data.get("age", 30)
    year = data.get("vehicle_year", 2020)
    current_year = 2025

    premium = base
    premium += int(base * AGE_FACTOR.get(insurance_type, 0) * age)

    if insurance_type == "auto":
        antiguedad = max(0, current_year - year)
        premium += int(base * YEAR_FACTOR * antiguedad)

    return premium


def _format_gs(amount: int) -> str:
    return f"Gs. {amount:,}".replace(",", ".")


class QuoterAgent(BaseAgent):

    AGENT_NAME = "QuoterAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()

        # ── Paso 0: Primer contacto ───────────────────────────────────────────
        if step == 0:
            ins_type = _normalize_type(msg)
            if ins_type:
                state["data"]["type"] = ins_type
                state["step"] = 1
                await self.set_collection_state(ctx, state)
                return AgentResponse(
                    message=self._ask_specific_data(ins_type),
                    agent_name=self.AGENT_NAME,
                )
            # No detectó tipo → preguntar
            state["step"] = 0
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=(
                    "¡Hola! 👋 Soy el cotizador de seguros.\n\n"
                    "¿Qué tipo de seguro querés cotizar?\n"
                    "• 🚗 *Auto*\n"
                    "• ❤️ *Vida*\n"
                    "• 🏠 *Hogar*\n"
                    "• 🏥 *Salud*"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Recibir tipo (si no se recibió en paso 0) ────────────────
        if step == 1 and "type" not in data:
            ins_type = _normalize_type(msg)
            if not ins_type:
                return AgentResponse(
                    message=(
                        "No pude entender el tipo de seguro. "
                        "Por favor elegí una opción:\n"
                        "• Auto  • Vida  • Hogar  • Salud"
                    ),
                    agent_name=self.AGENT_NAME,
                )
            data["type"] = ins_type
            state["data"] = data
            state["step"] = 1
            await self.set_collection_state(ctx, state)
            return AgentResponse(
                message=self._ask_specific_data(ins_type),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1→2: Recibir datos específicos ──────────────────────────────
        if step == 1:
            ins_type = data.get("type", "auto")
            num = _extract_number(msg)

            if ins_type == "auto":
                if "vehicle_year" not in data:
                    if num and 1980 <= num <= 2025:
                        data["vehicle_year"] = num
                    else:
                        return AgentResponse(
                            message="Por favor ingresá el año del vehículo (ej: 2019).",
                            agent_name=self.AGENT_NAME,
                        )
                if "age" not in data:
                    # Pedir edad del conductor
                    state["data"] = data
                    state["step"] = 1
                    state["sub_step"] = "age"
                    await self.set_collection_state(ctx, state)
                    return AgentResponse(
                        message="¿Cuántos años tenés? (edad del conductor principal)",
                        agent_name=self.AGENT_NAME,
                    )

            else:
                # Vida/Hogar/Salud → solo pedir edad
                if "age" not in data:
                    if num and 18 <= num <= 99:
                        data["age"] = num
                    else:
                        return AgentResponse(
                            message="¿Cuántos años tenés?",
                            agent_name=self.AGENT_NAME,
                        )

        # Recibir edad si sub_step == "age"
        if state.get("sub_step") == "age":
            num = _extract_number(msg)
            if num and 18 <= num <= 99:
                data["age"] = num
                state.pop("sub_step", None)
            else:
                return AgentResponse(
                    message="Por favor ingresá tu edad (ej: 32).",
                    agent_name=self.AGENT_NAME,
                )

        # ── Calcular cotización ───────────────────────────────────────────────
        ins_type = data.get("type", "auto")
        premium = _calculate_premium(ins_type, data)
        annual = premium
        monthly = premium // 12

        state["step"] = 2
        state["data"] = data
        state["data"]["premium_annual"] = annual
        await self.set_collection_state(ctx, state)

        vehicle_info = ""
        if ins_type == "auto":
            vehicle_info = f"\n🚗 Vehículo año: {data.get('vehicle_year', '—')}"

        return AgentResponse(
            message=(
                f"✅ *Cotización de Seguro de {ins_type.capitalize()}*\n"
                f"{vehicle_info}\n"
                f"👤 Edad: {data.get('age', '—')} años\n\n"
                f"💰 Prima anual: *{_format_gs(annual)}*\n"
                f"📅 Cuota mensual: *{_format_gs(monthly)}*\n\n"
                f"¿Querés continuar con esta póliza? Respondé *SÍ* para que te contacte un asesor "
                f"o *NO* para ver otras opciones."
            ),
            agent_name=self.AGENT_NAME,
        )

        # ── Paso 2: Confirmación ──────────────────────────────────────────────
        # (se maneja en la próxima llamada)

    async def _handle_confirmation(self, ctx: AgentContext, state: dict) -> AgentResponse:
        msg = ctx.message.lower()
        data = state.get("data", {})

        if any(w in msg for w in ["sí", "si", "yes", "confirmo", "dale", "ok", "adelante"]):
            # Crear deal en CRM
            ins_type = data.get("type", "auto")
            deal_data = {
                "title": f"Cotización Seguro {ins_type.capitalize()} — {ctx.contact.full_name}",
                "stage": "Cotización",
                "amount": data.get("premium_annual", 0),
                "custom_fields": {
                    "tipo_seguro": ins_type,
                    "vehiculo_anio": data.get("vehicle_year"),
                },
            }
            await self.save_to_crm(ctx, "create_deal", deal_data, f"Cotización de seguro {ins_type} generada")
            await self.clear_collection_state(ctx)

            return AgentResponse(
                message=(
                    "¡Perfecto! 🎉 Registré tu solicitud de cotización.\n"
                    "Un asesor se va a comunicar con vos en las próximas *2 horas* "
                    "para finalizar los detalles de tu póliza.\n\n"
                    "¿Hay algo más en lo que te pueda ayudar?"
                ),
                action="deal_created",
                agent_name=self.AGENT_NAME,
            )
        else:
            await self.clear_collection_state(ctx)
            return AgentResponse(
                message=(
                    "Entendido. Si en algún momento querés retomar la cotización, "
                    "escribime y con gusto te ayudo. 😊"
                ),
                agent_name=self.AGENT_NAME,
            )

    def _ask_specific_data(self, ins_type: str) -> str:
        if ins_type == "auto":
            return "¿Qué año es el vehículo a asegurar? (ej: 2021)"
        if ins_type == "vida":
            return "¿Cuántos años tenés? Necesito tu edad para calcular la prima."
        if ins_type == "hogar":
            return "¿Cuántos años tenés? Con eso puedo calcularte la cobertura de hogar."
        if ins_type == "salud":
            return "¿Cuántos años tenés? La prima de salud varía según la edad."
        return "¿Cuántos años tenés?"

    def get_tools(self) -> list:
        return []
