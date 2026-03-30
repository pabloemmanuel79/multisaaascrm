import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user
from app.models import Conversation, ConversationStatus, Message, Tenant, User
from app.schemas.conversation import ConversationResponse, MessageResponse

router = APIRouter()


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationResponse]:
    query = select(Conversation).where(Conversation.tenant_id == tenant.id)
    if status:
        query = query.where(Conversation.status == status)
    query = (
        query.order_by(Conversation.last_message_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    result = await db.execute(query)
    convs = result.scalars().all()
    return [ConversationResponse.model_validate(c) for c in convs]


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> list[MessageResponse]:
    # Verificar que la conversación pertenece al tenant
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant.id,
        )
    )
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )

    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    messages = msg_result.scalars().all()
    return [MessageResponse.model_validate(m) for m in messages]


@router.post("/{conversation_id}/takeover")
async def takeover(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant.id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )

    conv.status = ConversationStatus.human
    conv.human_agent_id = user.id

    # Registrar en timeline del contacto
    from app.models import Timeline, Event, EventType, EntityType
    import uuid as _uuid
    db.add(Timeline(
        id=_uuid.uuid4(),
        tenant_id=tenant.id,
        contact_id=conv.contact_id,
        event_type="human_takeover",
        description=f"Agente humano {user.full_name} tomó el control",
        entity_id=conv.id,
        entity_type="conversation",
        actor_id=user.id,
        actor_name=user.full_name,
    ))
    db.add(Event(
        id=_uuid.uuid4(),
        tenant_id=tenant.id,
        type=EventType.human_takeover,
        entity_id=conv.id,
        entity_type=EntityType.conversation,
        description=f"Takeover de {user.full_name}",
        actor_id=user.id,
    ))

    return {"status": "human"}


@router.post("/{conversation_id}/restore")
async def restore(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant.id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )

    conv.status = ConversationStatus.active
    conv.human_agent_id = None

    return {"status": "active"}
