"""
MatcherAgent — matching de propiedades disponibles.

Flujo:
  1. Leer datos de búsqueda del Deal activo del contacto (Redis state o DB)
  2. Buscar propiedades que coincidan (o simular en demo)
  3. Presentar las 3 mejores opciones con descripción atractiva
  4. Si el cliente quiere ver alguna → handoff a VisitSchedulerAgent
  5. Si quiere más opciones → buscar nuevamente con filtros ajustados
"""
from __future__ import annotations

import logging

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos el agente de búsqueda de propiedades de una inmobiliaria paraguaya.
Tu objetivo es presentar las mejores opciones disponibles según los criterios del cliente.
Describís las propiedades con entusiasmo pero con honestidad.
Conocés el mercado inmobiliario de Asunción y Gran Asunción.
Usás el voseo paraguayo. Siempre terminás ofreciendo agendar visitas.
"""

# Propiedades demo (en producción vendrían de DB/API)
DEMO_PROPERTIES = [
    {
        "id": "prop-001",
        "type": "Casa",
        "operation": "Compra",
        "zone": "Villa Morra",
        "bedrooms": 3,
        "bathrooms": 2,
        "area_m2": 180,
        "price_usd": 120_000,
        "description": "Casa moderna con jardín, garage 2 autos, pileta. A 2 cuadras del Shopping del Sol.",
        "amenities": ["pileta", "jardín", "garage", "seguridad 24h"],
    },
    {
        "id": "prop-002",
        "type": "Apartamento",
        "operation": "Compra",
        "zone": "Recoleta",
        "bedrooms": 2,
        "bathrooms": 1,
        "area_m2": 85,
        "price_usd": 75_000,
        "description": "Apto luminoso en torre nueva, vista panorámica, amenities completos.",
        "amenities": ["gimnasio", "rooftop", "seguridad 24h", "estacionamiento"],
    },
    {
        "id": "prop-003",
        "type": "Casa",
        "operation": "Alquiler",
        "zone": "Luque",
        "bedrooms": 3,
        "bathrooms": 2,
        "area_m2": 200,
        "price_usd": 800,
        "description": "Casa amplia en barrio cerrado, tranquilo, ideal para familia.",
        "amenities": ["pileta", "jardín", "portería", "cámaras"],
    },
    {
        "id": "prop-004",
        "type": "Apartamento",
        "operation": "Alquiler",
        "zone": "Asunción Centro",
        "bedrooms": 1,
        "bathrooms": 1,
        "area_m2": 55,
        "price_usd": 450,
        "description": "Studio moderno en pleno centro, ideal para profesional. Incluye internet.",
        "amenities": ["internet", "seguridad", "estacionamiento"],
    },
    {
        "id": "prop-005",
        "type": "Casa",
        "operation": "Compra",
        "zone": "Fernando de la Mora",
        "bedrooms": 4,
        "bathrooms": 3,
        "area_m2": 250,
        "price_usd": 90_000,
        "description": "Casa familiar grande con patio, quincho y doble garage.",
        "amenities": ["quincho", "patio", "doble garage", "depósito"],
    },
]


def _format_price(prop: dict) -> str:
    p = prop.get("price_usd", 0)
    op = prop.get("operation", "Compra")
    if op == "Alquiler":
        return f"USD {p:,}/mes".replace(",", ".")
    return f"USD {p:,}".replace(",", ".")


def _match_properties(search_params: dict, limit: int = 3) -> list[dict]:
    """Filtra propiedades demo según parámetros. En producción usa DB."""
    results = []
    operation = search_params.get("operation", "Compra")
    budget_usd = search_params.get("budget_usd") or 9_999_999
    bedrooms = search_params.get("bedrooms")
    zone = search_params.get("zone", "").lower()

    for prop in DEMO_PROPERTIES:
        # Filtrar por operación
        if prop["operation"].lower() != operation.lower():
            continue

        # Filtrar por presupuesto (margen 20%)
        if prop["price_usd"] > budget_usd * 1.2:
            continue

        # Filtrar por dormitorios si se especificaron
        if bedrooms and abs(prop["bedrooms"] - bedrooms) > 1:
            continue

        results.append(prop)
        if len(results) >= limit:
            break

    # Si no hay match exacto, devolver los primeros N del mismo tipo de operación
    if not results:
        results = [p for p in DEMO_PROPERTIES if p["operation"].lower() == operation.lower()][:limit]

    return results[:limit]


def _format_property_card(idx: int, prop: dict) -> str:
    amenities = ", ".join(prop.get("amenities", [])[:3])
    return (
        f"*{idx}. {prop['type']} en {prop['zone']}*\n"
        f"🛏️ {prop['bedrooms']} dorms | 🚿 {prop['bathrooms']} baños | 📐 {prop['area_m2']}m²\n"
        f"💰 {_format_price(prop)}\n"
        f"_{prop['description']}_\n"
        f"✨ {amenities}"
    )


class MatcherAgent(BaseAgent):

    AGENT_NAME = "MatcherAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # ── Paso 0: Buscar y presentar propiedades ────────────────────────────
        if step == 0:
            # Obtener parámetros de búsqueda del deal activo o estado previo
            search_params = data.get("search_params") or await self._get_search_params(ctx)

            if not search_params:
                return AgentResponse(
                    message=(
                        "Para mostrarte propiedades necesito conocer tu búsqueda. "
                        "¿Qué tipo de propiedad buscás y en qué zona?"
                    ),
                    handoff_to="QualifierAgent",
                    agent_name=self.AGENT_NAME,
                )

            properties = _match_properties(search_params)
            data["properties"] = properties
            data["search_params"] = search_params
            state["step"] = 1
            state["data"] = data
            await self.set_collection_state(ctx, state)

            if not properties:
                return AgentResponse(
                    message=(
                        "No encontré propiedades que coincidan exactamente con tu búsqueda. 😔\n\n"
                        "¿Querés que amplíe los filtros o revisemos el presupuesto?"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            cards = "\n\n".join(_format_property_card(i + 1, p) for i, p in enumerate(properties))
            operation = search_params.get("operation", "operación")

            return AgentResponse(
                message=(
                    f"🏠 Encontré *{len(properties)} opciones* para tu búsqueda de {operation.lower()}:\n\n"
                    f"{cards}\n\n"
                    f"¿Te interesa visitar alguna? Indicame el *número* de la propiedad "
                    f"o escribí *MÁS* para ver otras opciones."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Selección del cliente ─────────────────────────────────────
        if step == 1:
            properties = data.get("properties", [])

            # Cliente quiere más opciones
            if any(w in msg_lower for w in ["más", "otras", "más opciones", "ver más", "otro"]):
                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message=(
                        "Claro, voy a buscar más opciones. 🔍\n\n"
                        "¿Querés cambiar algún criterio de búsqueda? "
                        "(zona, presupuesto, tipo de propiedad)"
                    ),
                    handoff_to="QualifierAgent",
                    agent_name=self.AGENT_NAME,
                )

            # Detectar número de propiedad seleccionada
            import re
            nums = re.findall(r'\b[123]\b', msg)
            if nums:
                idx = int(nums[0]) - 1
                if 0 <= idx < len(properties):
                    selected = properties[idx]
                    data["selected_property"] = selected
                    state["step"] = 2
                    state["data"] = data
                    await self.set_collection_state(ctx, state)

                    return AgentResponse(
                        message=(
                            f"Excelente elección! 🎉\n\n"
                            f"*{selected['type']} en {selected['zone']}*\n"
                            f"{selected['description']}\n\n"
                            f"¿Querés agendar una visita para conocerla en persona? "
                            f"Respondé *SÍ* para coordinar la visita."
                        ),
                        agent_name=self.AGENT_NAME,
                    )

            # Cliente quiere visitar (sin especificar número)
            if any(w in msg_lower for w in ["sí", "si", "visitar", "ver", "quiero ir"]):
                if properties:
                    selected = properties[0]
                    data["selected_property"] = selected
                    state["data"] = data
                    await self.set_collection_state(ctx, state)
                    return AgentResponse(
                        message=f"¡Genial! Voy a coordinar la visita a la propiedad. 📅",
                        handoff_to="VisitSchedulerAgent",
                        agent_name=self.AGENT_NAME,
                    )

            return AgentResponse(
                message=(
                    "¿Te interesa alguna de las opciones?\n"
                    "• Escribí *1*, *2* o *3* para elegir una\n"
                    "• Escribí *MÁS* para ver otras propiedades"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Confirmar visita ──────────────────────────────────────────
        if step == 2:
            if any(w in msg_lower for w in ["sí", "si", "yes", "dale", "ok", "quiero"]):
                await self.clear_collection_state(ctx)
                return AgentResponse(
                    message="¡Perfecto! Voy a coordinar la visita. 📅",
                    handoff_to="VisitSchedulerAgent",
                    agent_name=self.AGENT_NAME,
                )

            await self.clear_collection_state(ctx)
            return AgentResponse(
                message=(
                    "Entendido. Cuando quieras visitar alguna propiedad, "
                    "escribime y coordinamos. 😊"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Querés ver propiedades disponibles?",
            agent_name=self.AGENT_NAME,
        )

    async def _get_search_params(self, ctx: AgentContext) -> dict | None:
        """Lee los parámetros de búsqueda del deal activo del contacto."""
        if not ctx.db:
            return {"operation": "Compra", "budget_usd": 100_000}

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
                "operation": cf.get("operacion", "Compra"),
                "budget_usd": cf.get("presupuesto_max_usd"),
                "zone": cf.get("zona_preferida"),
                "property_type": cf.get("tipo_propiedad"),
                "bedrooms": cf.get("dormitorios"),
            }
        except Exception as e:
            logger.warning("Error obteniendo search params: %s", e)
            return None

    def get_tools(self) -> list:
        return []
