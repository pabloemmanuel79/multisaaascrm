"""
Webhook de WhatsApp Meta.
GET  /webhook/whatsapp → verificación del webhook
POST /webhook/whatsapp → mensajes entrantes
"""
import asyncio
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db
from app.models import (
    Contact,
    ContactStatus,
    Conversation,
    ConversationStatus,
    LeadSource,
    Message,
    MessageRole,
    MessageType,
    Tenant,
)
from app.services.contact_service import create_contact
from app.schemas.contact import ContactCreate
from app.services.whatsapp_service import (
    extract_message_from_webhook,
    send_message,
    verify_webhook_signature,
)

router = APIRouter()


# ─── Verificación Meta ────────────────────────────────────────────────────────

@router.get("")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.META_VERIFY_TOKEN:
        return int(hub_challenge)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"error": "Token de verificación inválido"},
    )


# ─── Recepción de mensajes ────────────────────────────────────────────────────

@router.post("")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> dict:
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not verify_webhook_signature(body, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Firma inválida"},
        )

    payload: dict[str, Any] = await request.json()

    # Extraer mensaje del payload de Meta
    msg_data = extract_message_from_webhook(payload)
    if not msg_data:
        # Evento de status (leído, entregado, etc.) — ignorar
        return {"status": "ok"}

    # Buscar tenant por phone_number_id en metadata
    phone_number_id = (
        payload.get("entry", [{}])[0]
        .get("changes", [{}])[0]
        .get("value", {})
        .get("metadata", {})
        .get("phone_number_id", "")
    )

    # En producción: mapear phone_number_id → tenant_id
    # Por ahora buscamos el primer tenant activo (demo)
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.is_active == True).limit(1)  # noqa: E712
    )
    tenant = tenant_result.scalar_one_or_none()
    if not tenant:
        return {"status": "ok"}

    # Procesar en background para responder 200 inmediatamente
    background_tasks.add_task(
        _process_whatsapp_message,
        tenant_id=str(tenant.id),
        tenant_industry=tenant.industry.value,
        msg_data=msg_data,
    )

    return {"status": "ok"}


async def _process_whatsapp_message(
    tenant_id: str,
    tenant_industry: str,
    msg_data: dict[str, Any],
) -> None:
    """
    Procesa el mensaje en background:
    1. Busca/crea contacto
    2. Busca/crea conversación activa
    3. Guarda mensaje
    4. Llama al agente IA
    5. Guarda respuesta y envía por WhatsApp
    """
    async with AsyncSessionLocal() as db:
        try:
            t_uuid = uuid.UUID(tenant_id)
            phone = msg_data["from_phone"]
            contact_name = msg_data.get("contact_name", "")
            text_content = msg_data.get("text", "")
            msg_type = msg_data.get("type", "text")

            # 1. Buscar o crear contacto
            contact_result = await db.execute(
                select(Contact).where(
                    Contact.phone_whatsapp == phone,
                    Contact.tenant_id == t_uuid,
                )
            )
            contact = contact_result.scalar_one_or_none()

            if not contact:
                contact_data = ContactCreate(
                    full_name=contact_name or phone,
                    phone_whatsapp=phone,
                    lead_source="whatsapp",
                )
                contact = await create_contact(db, contact_data, t_uuid)
                await db.flush()

            # 2. Buscar conversación activa o crear nueva
            conv_result = await db.execute(
                select(Conversation).where(
                    Conversation.contact_id == contact.id,
                    Conversation.status.in_([
                        ConversationStatus.active,
                        ConversationStatus.waiting,
                    ]),
                    Conversation.tenant_id == t_uuid,
                ).order_by(Conversation.created_at.desc()).limit(1)
            )
            conversation = conv_result.scalar_one_or_none()

            if not conversation:
                conversation = Conversation(
                    id=uuid.uuid4(),
                    tenant_id=t_uuid,
                    contact_id=contact.id,
                    current_agent=f"{tenant_industry.capitalize()}Agent",
                    status=ConversationStatus.active,
                    last_message_at=datetime.utcnow(),
                )
                db.add(conversation)
                await db.flush()

            # 3. Guardar mensaje entrante
            content = text_content or f"[{msg_type}]"
            incoming = Message(
                id=uuid.uuid4(),
                conversation_id=conversation.id,
                tenant_id=t_uuid,
                role=MessageRole.user,
                content=content,
                message_type=MessageType.text if msg_type == "text" else MessageType.document,
                metadata={"wa_id": msg_data.get("wa_id"), "timestamp": msg_data.get("timestamp")},
            )
            db.add(incoming)

            # Actualizar last_message_at
            conversation.last_message_at = datetime.utcnow()
            conversation.status = ConversationStatus.active

            await db.flush()

            # 4. Llamar al agente IA (solo si hay texto)
            ai_response = None
            if text_content and conversation.status != ConversationStatus.human:
                try:
                    from app.agents.router import get_agent_for_tenant

                    class _FakeTenant:
                        id = t_uuid
                        industry = type("I", (), {"value": tenant_industry})()

                    agent = get_agent_for_tenant(_FakeTenant())
                    ai_response = await agent.process_message(
                        conversation_id=str(conversation.id),
                        message=text_content,
                        tenant=_FakeTenant(),
                        contact=contact,
                        db=db,
                    )
                except NotImplementedError:
                    ai_response = None
                except Exception:
                    ai_response = None

            # 5. Guardar respuesta y enviar
            if ai_response and settings.META_PHONE_NUMBER_ID:
                outgoing = Message(
                    id=uuid.uuid4(),
                    conversation_id=conversation.id,
                    tenant_id=t_uuid,
                    role=MessageRole.assistant,
                    content=ai_response,
                    message_type=MessageType.text,
                )
                db.add(outgoing)

                try:
                    await send_message(phone, ai_response, access_token="")
                except Exception:
                    pass  # No bloquear por fallo de envío

            await db.commit()

        except Exception:
            await db.rollback()
