import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_tenant, get_current_user
from app.core.redis import cache_delete_pattern
from app.models import Contact, Tenant, User
from app.schemas.contact import (
    ContactCreate,
    ContactListResponse,
    ContactResponse,
    ContactUpdate,
    TimelineEntryResponse,
)
from app.schemas.deal import DealResponse
from app.schemas.conversation import ConversationResponse
from app.services.contact_service import (
    create_contact,
    get_contact_by_id,
    get_contact_timeline,
    get_contacts,
    update_contact,
)

router = APIRouter()


@router.get("", response_model=ContactListResponse)
async def list_contacts(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    status: str | None = Query(None),
    lead_source: str | None = Query(None),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> ContactListResponse:
    contacts, total = await get_contacts(
        db, tenant.id, page, per_page, search, status, lead_source
    )
    return ContactListResponse(
        data=[ContactResponse.model_validate(c) for c in contacts],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact_endpoint(
    data: ContactCreate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> ContactResponse:
    contact = await create_contact(db, data, tenant.id, actor_id=user.id)
    await cache_delete_pattern(f"kpis:{tenant.id}")
    return ContactResponse.model_validate(contact)


@router.get("/{contact_id}")
async def get_contact(
    contact_id: uuid.UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> dict:
    contact = await get_contact_by_id(db, contact_id, tenant.id)
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )

    timeline = await get_contact_timeline(db, contact.id, tenant.id)

    return {
        **ContactResponse.model_validate(contact).model_dump(),
        "timeline": [TimelineEntryResponse.model_validate(t).model_dump() for t in timeline],
        "deals": [DealResponse.model_validate(d).model_dump() for d in contact.deals],
        "conversations": [ConversationResponse.model_validate(c).model_dump() for c in contact.conversations],
    }


@router.put("/{contact_id}", response_model=ContactResponse)
async def update_contact_endpoint(
    contact_id: uuid.UUID,
    data: ContactUpdate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
) -> ContactResponse:
    contact = await get_contact_by_id(db, contact_id, tenant.id)
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Recurso no encontrado"},
        )
    contact = await update_contact(db, contact, data, actor_id=user.id)
    await cache_delete_pattern(f"kpis:{tenant.id}")
    return ContactResponse.model_validate(contact)
