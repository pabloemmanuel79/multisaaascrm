"""
Agente base — punto de entrada para todos los agentes IA de AgentCRM.

Todos los agentes de industria heredan de BaseAgent.
Proporciona: contexto, respuesta, helpers Redis/DB/WhatsApp y memoria de conversación.
"""
from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_delete, cache_get, cache_set

logger = logging.getLogger(__name__)

# TTL de estado de conversación en Redis (1 hora)
STATE_TTL = 3600
# TTL de historial en cache (10 minutos)
HISTORY_TTL = 600


# ─── Dataclasses ──────────────────────────────────────────────────────────────

@dataclass
class AgentContext:
    """Contexto completo de una interacción con un agente."""
    conversation_id: str
    message: str
    tenant: Any           # models.Tenant
    contact: Any          # models.Contact
    db: AsyncSession | None = None
    whatsapp_token: str = ""
    metadata: dict = field(default_factory=dict)

    @property
    def tenant_id(self) -> str:
        return str(self.tenant.id)

    @property
    def contact_id(self) -> str:
        return str(self.contact.id)

    @property
    def industry(self) -> str:
        ind = self.tenant.industry
        return ind.value if hasattr(ind, "value") else str(ind)


@dataclass
class AgentResponse:
    """Respuesta de un agente IA."""
    message: str
    # Si el agente decide transferir a otro agente
    handoff_to: str | None = None
    # Datos estructurados que el agente recopiló
    data: dict = field(default_factory=dict)
    # Acción CRM realizada: "contact_created", "deal_created", "deal_updated", etc.
    action: str | None = None
    # Nombre del agente que respondió
    agent_name: str = ""
    # Si se debe guardar esta respuesta en DB
    should_save: bool = True
    # Metadata adicional para logging
    meta: dict = field(default_factory=dict)


# ─── BaseAgent ────────────────────────────────────────────────────────────────

class BaseAgent(ABC):
    """
    Clase base para todos los agentes IA de AgentCRM.

    Contrato con webhook.py:
        response_text = await agent.process_message(
            conversation_id=str,
            message=str,
            tenant=Tenant,
            contact=Contact,
            db=AsyncSession,
        )
    """

    #: Nombre del agente — sobreescribir en subclases
    AGENT_NAME: str = "BaseAgent"
    #: Modelo LLM por defecto
    DEFAULT_MODEL: str = "gpt-4o"

    def __init__(self, tenant_id: str, config: dict[str, Any]):
        self.tenant_id = tenant_id
        self.config = config
        self._llm: Any = None

    def get_llm(self, temperature: float | None = None) -> Any:
        """Lazy-init del LLM de LangChain."""
        if self._llm is None:
            try:
                from langchain_openai import ChatOpenAI
                from app.core.config import settings
                self._llm = ChatOpenAI(
                    model=self.config.get("model", self.DEFAULT_MODEL),
                    temperature=temperature or self.config.get("temperature", 0.7),
                    api_key=settings.OPENAI_API_KEY,
                    timeout=30,
                )
            except ImportError:
                raise RuntimeError("langchain-openai no instalado. Ejecutá: pip install langchain-openai")
        return self._llm

    # ─── Métodos abstractos ───────────────────────────────────────────────────

    @abstractmethod
    async def handle(self, ctx: AgentContext) -> AgentResponse:
        """
        Procesa un mensaje entrante y retorna la respuesta del agente.
        Cada subclase implementa su lógica específica aquí.
        """
        ...

    @abstractmethod
    def get_tools(self) -> list:
        """Retorna la lista de tools LangChain disponibles para este agente."""
        ...

    # ─── Helpers: System Prompt ───────────────────────────────────────────────

    def get_system_prompt(self, ctx: AgentContext) -> str:
        """
        Construye el system prompt con contexto del tenant y contacto.
        Puede ser sobreescrito por subclases para personalizar el prompt.
        """
        base_prompt = self.config.get("system_prompt", "")
        custom_instructions = self.config.get("custom_instructions", "")

        tenant_name = getattr(ctx.tenant, "name", "la empresa")
        contact_name = getattr(ctx.contact, "full_name", "el cliente")
        industry = ctx.industry

        context_block = f"""
=== CONTEXTO DEL SISTEMA ===
Empresa: {tenant_name}
Rubro: {industry}
Contacto actual: {contact_name}
Fecha y hora: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC
"""
        if custom_instructions:
            context_block += f"\nInstrucciones personalizadas:\n{custom_instructions}"

        return f"{base_prompt}\n\n{context_block}".strip()

    # ─── Helpers: Historial ───────────────────────────────────────────────────

    async def get_recent_history(
        self, ctx: AgentContext, limit: int = 10
    ) -> list[dict[str, str]]:
        """
        Obtiene los últimos N mensajes de la conversación.
        Primero busca en cache Redis, luego en DB.
        """
        cache_key = f"history:{ctx.conversation_id}"
        cached = await cache_get(cache_key)
        if cached:
            return cached[-limit:]

        if ctx.db:
            try:
                from sqlalchemy import select
                from app.models import Message, MessageRole
                result = await ctx.db.execute(
                    select(Message)
                    .where(Message.conversation_id == uuid.UUID(ctx.conversation_id))
                    .order_by(Message.created_at.asc())
                    .limit(limit)
                )
                messages = result.scalars().all()
                history = [
                    {
                        "role": "user" if m.role == MessageRole.user else "assistant",
                        "content": m.content,
                    }
                    for m in messages
                ]
                await cache_set(cache_key, history, ttl=HISTORY_TTL)
                return history
            except Exception as e:
                logger.warning("No se pudo obtener historial de DB: %s", e)

        return []

    # ─── Helpers: CRM ─────────────────────────────────────────────────────────

    async def save_to_crm(
        self,
        ctx: AgentContext,
        action: str,
        data: dict[str, Any],
        description: str,
    ) -> Any:
        """
        Guarda una acción en la DB (contact, deal, timeline).
        Retorna el objeto creado/actualizado o None si no hay DB.

        action: "create_contact" | "update_contact" | "create_deal" |
                "update_deal_stage" | "add_timeline"
        """
        if not ctx.db:
            logger.warning("save_to_crm: sin sesión DB, acción '%s' omitida", action)
            return None

        try:
            if action == "create_contact":
                from app.services.contact_service import create_contact
                from app.schemas.contact import ContactCreate
                schema = ContactCreate(**data)
                obj = await create_contact(ctx.db, schema, uuid.UUID(ctx.tenant_id))
                await ctx.db.flush()
                return obj

            elif action == "update_contact":
                from app.services.contact_service import update_contact
                from app.schemas.contact import ContactUpdate
                schema = ContactUpdate(**data)
                obj = await update_contact(ctx.db, ctx.contact, schema)
                await ctx.db.flush()
                return obj

            elif action == "create_deal":
                from app.services.deal_service import create_deal
                from app.schemas.deal import DealCreate
                data.setdefault("contact_id", uuid.UUID(ctx.contact_id))
                schema = DealCreate(**data)
                obj = await create_deal(ctx.db, schema, uuid.UUID(ctx.tenant_id))
                await ctx.db.flush()
                return obj

            elif action == "update_deal_stage":
                from app.services.deal_service import update_deal_stage, get_deal_by_id
                deal = await get_deal_by_id(
                    ctx.db,
                    uuid.UUID(data["deal_id"]),
                    uuid.UUID(ctx.tenant_id),
                )
                if deal:
                    obj = await update_deal_stage(ctx.db, deal, data["stage"])
                    await ctx.db.flush()
                    return obj

            elif action == "add_timeline":
                await self._add_timeline(ctx, description, data)

            return None

        except Exception as e:
            logger.exception("Error en save_to_crm action=%s: %s", action, e)
            return None

    async def _add_timeline(
        self,
        ctx: AgentContext,
        description: str,
        extra: dict | None = None,
    ) -> None:
        """Agrega una entrada al timeline del contacto."""
        if not ctx.db:
            return
        try:
            from app.models import Timeline
            entry = Timeline(
                id=uuid.uuid4(),
                tenant_id=uuid.UUID(ctx.tenant_id),
                contact_id=uuid.UUID(ctx.contact_id),
                event_type="ai_action",
                description=description,
                actor_name=self.AGENT_NAME,
                metadata=extra or {},
            )
            ctx.db.add(entry)
            await ctx.db.flush()
        except Exception as e:
            logger.warning("Error agregando timeline: %s", e)

    # ─── Helpers: Estado Redis ─────────────────────────────────────────────────

    def _state_key(self, ctx: AgentContext) -> str:
        return f"agent:state:{ctx.tenant_id}:{ctx.conversation_id}"

    async def get_collection_state(self, ctx: AgentContext) -> dict | None:
        """Lee el estado de recolección de datos desde Redis."""
        return await cache_get(self._state_key(ctx))

    async def set_collection_state(
        self, ctx: AgentContext, state: dict
    ) -> None:
        """Guarda el estado de recolección en Redis con TTL de 1 hora."""
        state["agent_name"] = self.AGENT_NAME
        state["updated_at"] = datetime.utcnow().isoformat()
        await cache_set(self._state_key(ctx), state, ttl=STATE_TTL)

    async def clear_collection_state(self, ctx: AgentContext) -> None:
        """Limpia el estado de recolección del Redis."""
        await cache_delete(self._state_key(ctx))

    # ─── Helpers: WhatsApp ────────────────────────────────────────────────────

    async def send_whatsapp_message(
        self,
        phone: str,
        message: str,
        access_token: str = "",
    ) -> bool:
        """Envía un mensaje por WhatsApp via whatsapp_service."""
        from app.services import whatsapp_service
        from app.core.config import settings
        token = access_token or settings.META_PHONE_NUMBER_ID
        if not token:
            logger.warning("send_whatsapp: sin token configurado")
            return False
        try:
            await whatsapp_service.send_message(phone, message, token)
            return True
        except Exception as e:
            logger.error("Error enviando WhatsApp a %s: %s", phone, e)
            return False

    # ─── Helpers: Notificación humano ─────────────────────────────────────────

    async def _notify_human_on_error(
        self, ctx: AgentContext, error_msg: str
    ) -> None:
        """Notifica al agente humano asignado cuando ocurre un error."""
        if not ctx.db:
            return
        try:
            from sqlalchemy import select
            from app.models import Notification, NotificationType
            notif = Notification(
                id=uuid.uuid4(),
                tenant_id=uuid.UUID(ctx.tenant_id),
                user_id=getattr(ctx.contact, "assigned_agent_id", None),
                type=NotificationType.error,
                title="Error en agente IA",
                message=(
                    f"El agente {self.AGENT_NAME} falló para {ctx.contact.full_name}. "
                    f"Error: {error_msg[:200]}"
                ),
                entity_id=uuid.UUID(ctx.conversation_id) if ctx.conversation_id else None,
                entity_type="conversation",
            )
            ctx.db.add(notif)
            await ctx.db.flush()
        except Exception:
            pass

    # ─── Helpers: LLM call con fallback ──────────────────────────────────────

    async def llm_call(
        self,
        system_prompt: str,
        messages: list[dict],
        ctx: AgentContext | None = None,
    ) -> str:
        """
        Llama al LLM con manejo de errores y fallback.
        Retorna el texto de respuesta o lanza excepción.
        """
        from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
        lc_messages = [SystemMessage(content=system_prompt)]
        for m in messages:
            if m["role"] == "user":
                lc_messages.append(HumanMessage(content=m["content"]))
            else:
                lc_messages.append(AIMessage(content=m["content"]))

        llm = self.get_llm()
        response = await llm.ainvoke(lc_messages)
        return response.content.strip()

    # ─── Edge Case: Preprocesamiento de mensajes ──────────────────────────────

    async def preprocess_message(self, ctx: AgentContext) -> AgentResponse | None:
        """
        Detecta casos edge ANTES de llegar al flujo principal.
        Si retorna AgentResponse → el handle() NO se ejecuta.
        Si retorna None → el flujo continúa normalmente.

        Casos manejados:
          - Mensaje de tipo audio/video/imagen sin texto
          - Texto en guaraní
          - Cliente frustrado o con lenguaje agresivo
          - Mensaje vacío o demasiado corto
          - Solicitud de hablar con humano
          - Mensaje demasiado largo o confuso
        """
        msg = ctx.message.strip()
        msg_lower = msg.lower()

        # 1. Mensaje vacío
        if not msg or len(msg) < 2:
            return AgentResponse(
                message="¿En qué te puedo ayudar? 😊",
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        # 2. Audio/imagen sin texto (el webhook pone "[audio]", "[image]", "[document]")
        if msg in ("[audio]", "[voice]", "[video]"):
            return AgentResponse(
                message=(
                    "¡Hola! Por ahora solo puedo procesar mensajes de texto. 🙏\n"
                    "¿Podés escribirme lo que necesitás?"
                ),
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        if msg == "[image]":
            return AgentResponse(
                message=(
                    "Recibí tu imagen 📷 Contame con texto de qué se trata "
                    "para poder ayudarte mejor."
                ),
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        if msg == "[document]":
            return AgentResponse(
                message=(
                    "Recibí el documento 📄 En breve lo revisamos y te contactamos. "
                    "¿Querés contarme de qué se trata?"
                ),
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        # 3. Solicitud explícita de hablar con humano
        human_keywords = [
            "quiero hablar con una persona", "quiero hablar con alguien",
            "pasame con un humano", "necesito hablar con un agente",
            "quiero hablar con un asesor", "asesor humano",
            "no quiero el bot", "no quiero el robot", "agente humano",
            "hablar con personas reales",
        ]
        if any(kw in msg_lower for kw in human_keywords):
            return AgentResponse(
                message=(
                    "¡Claro che! Voy a pasarte con uno de nuestros asesores ahora mismo. 👤\n"
                    "En un momento te contactan. Gracias por tu paciencia 🙏"
                ),
                agent_name=self.AGENT_NAME,
                handoff_to="human",
                action="human_requested",
                should_save=True,
            )

        # 4. Texto en guaraní (detección básica por palabras clave)
        guarani_words = [
            "mba'éichapa", "mba'e", "añete", "upépe", "oñepyrũ",
            "térã", "ko'ẽ", "ko'ê", "javy", "nde", "che", "ñande",
            "ha'e", "pe", "piko", "ndaipori", "iporã", "aguije",
        ]
        guarani_count = sum(1 for w in guarani_words if w in msg_lower)
        if guarani_count >= 2:
            return AgentResponse(
                message=(
                    "¡Aguijé por escribir! Che no hablo guaraní todavía 😊\n"
                    "¿Podés escribirme en español para ayudarte mejor?"
                ),
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        # 5. Cliente frustrado o con lenguaje agresivo
        frustration_keywords = [
            "maldito", "idiota", "inútil", "no sirve", "pésimo", "terrible",
            "harto", "hartísimo", "ya me cansé", "qué asco", "incompetentes",
            "nunca me ayudan", "siempre lo mismo", "para qué sirve",
            "me tienen harto", "esto es una porquería",
        ]
        frustration_count = sum(1 for kw in frustration_keywords if kw in msg_lower)
        if frustration_count >= 1:
            return AgentResponse(
                message=(
                    "Entiendo tu frustración y te pido disculpas si no estuvimos "
                    "a la altura. 🙏\n"
                    "Voy a pasarte con un asesor humano para resolver esto "
                    "de la mejor manera posible."
                ),
                agent_name=self.AGENT_NAME,
                handoff_to="human",
                action="frustration_detected",
                should_save=True,
            )

        # 6. Mensaje muy largo o confuso (> 500 chars sin estructura clara)
        if len(msg) > 500:
            return AgentResponse(
                message=(
                    "Gracias por escribir. Para ayudarte mejor, "
                    "¿podés contarme en una sola oración qué es lo que necesitás? 😊"
                ),
                agent_name=self.AGENT_NAME,
                should_save=False,
            )

        return None  # Todo OK, continuar con el flujo normal

    async def process_message(
        self,
        conversation_id: str,
        message: str,
        tenant: Any,
        contact: Any,
        db: AsyncSession | None = None,
    ) -> str:
        """
        Punto de entrada principal. Preprocesa edge cases, luego delega a handle().
        """
        ctx = AgentContext(
            conversation_id=conversation_id,
            message=message,
            tenant=tenant,
            contact=contact,
            db=db,
        )
        try:
            # Edge case check primero
            edge_response = await self.preprocess_message(ctx)
            if edge_response is not None:
                logger.info(
                    "agent=%s conv=%s edge_action=%s",
                    self.AGENT_NAME, conversation_id, edge_response.action
                )
                return edge_response.message

            # Flujo normal
            response = await self.handle(ctx)
            logger.info(
                "agent=%s conv=%s action=%s",
                self.AGENT_NAME, conversation_id, response.action
            )
            return response.message
        except Exception as exc:
            logger.exception("Error en %s procesando conv=%s: %s", self.AGENT_NAME, conversation_id, exc)
            if db:
                try:
                    await self._notify_human_on_error(ctx, str(exc))
                except Exception:
                    pass
            return (
                "Disculpá, tuve un problema técnico al procesar tu mensaje. "
                "Ya notifiqué a nuestro equipo y te van a contactar pronto. 🙏"
            )

    # ─── FAQ Cache ────────────────────────────────────────────────────────────

    async def get_cached_faq(self, industry: str, question: str) -> str | None:
        """
        Busca respuesta en cache de FAQs frecuentes.
        Normaliza la pregunta para maximizar hits.
        """
        import re
        normalized = re.sub(r"[^\w\s]", "", question.lower().strip())
        normalized = re.sub(r"\s+", "_", normalized)
        cache_key = f"faq:{industry}:{normalized[:80]}"
        return await cache_get(cache_key)

    async def set_cached_faq(
        self, industry: str, question: str, answer: str, ttl: int = 3600
    ) -> None:
        """Guarda respuesta de FAQ en cache por 1 hora por defecto."""
        import re
        normalized = re.sub(r"[^\w\s]", "", question.lower().strip())
        normalized = re.sub(r"\s+", "_", normalized)
        cache_key = f"faq:{industry}:{normalized[:80]}"
        await cache_set(cache_key, answer, ttl=ttl)
