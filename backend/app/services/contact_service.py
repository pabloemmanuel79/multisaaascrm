import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Contact, ContactStatus, Event, EventType, EntityType, Timeline
from app.schemas.contact import ContactCreate, ContactUpdate


async def get_contacts(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    page: int = 1,
    per_page: int = 20,
    search: str | None = None,
    status: str | None = None,
    lead_source: str | None = None,
) -> tuple[list[Contact], int]:
    query = select(Contact).where(Contact.tenant_id == tenant_id)

    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Contact.full_name.ilike(pattern),
                Contact.phone_whatsapp.ilike(pattern),
                Contact.email.ilike(pattern),
                Contact.document_number.ilike(pattern),
            )
        )
    if status:
        query = query.where(Contact.status == status)
    if lead_source:
        query = query.where(Contact.lead_source == lead_source)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(Contact.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    contacts = result.scalars().all()
    return list(contacts), total


async def get_contact_by_id(
    db: AsyncSession, contact_id: uuid.UUID, tenant_id: uuid.UUID
) -> Contact | None:
    result = await db.execute(
        select(Contact)
        .where(Contact.id == contact_id, Contact.tenant_id == tenant_id)
        .options(
            selectinload(Contact.deals),
            selectinload(Contact.conversations),
            selectinload(Contact.timeline_entries),
        )
    )
    return result.scalar_one_or_none()


async def get_contact_by_phone(
    db: AsyncSession, phone: str, tenant_id: uuid.UUID
) -> Contact | None:
    result = await db.execute(
        select(Contact).where(
            Contact.phone_whatsapp == phone,
            Contact.tenant_id == tenant_id,
        )
    )
    return result.scalar_one_or_none()


async def create_contact(
    db: AsyncSession,
    data: ContactCreate,
    tenant_id: uuid.UUID,
    actor_id: uuid.UUID | None = None,
) -> Contact:
    contact = Contact(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        full_name=data.full_name,
        document_number=data.document_number,
        phone_whatsapp=data.phone_whatsapp,
        email=data.email,
        city=data.city,
        lead_source=data.lead_source,
        assigned_agent_id=data.assigned_agent_id,
        custom_fields=data.custom_fields,
        notes=data.notes,
        score=0,
        status=ContactStatus.active,
    )
    db.add(contact)
    await db.flush()

    # Timeline + Event
    db.add(Timeline(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        contact_id=contact.id,
        event_type="contact_created",
        description=f"Contacto creado via {data.lead_source}",
        actor_id=actor_id,
    ))
    db.add(Event(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        type=EventType.contact_created,
        entity_id=contact.id,
        entity_type=EntityType.contact,
        description=f"Nuevo contacto: {contact.full_name}",
        actor_id=actor_id,
    ))

    return contact


async def update_contact(
    db: AsyncSession,
    contact: Contact,
    data: ContactUpdate,
    actor_id: uuid.UUID | None = None,
) -> Contact:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(contact, field, value)

    db.add(Timeline(
        id=uuid.uuid4(),
        tenant_id=contact.tenant_id,
        contact_id=contact.id,
        event_type="contact_updated",
        description=f"Contacto actualizado: {', '.join(update_data.keys())}",
        actor_id=actor_id,
        metadata={"fields_changed": list(update_data.keys())},
    ))
    db.add(Event(
        id=uuid.uuid4(),
        tenant_id=contact.tenant_id,
        type=EventType.contact_updated,
        entity_id=contact.id,
        entity_type=EntityType.contact,
        description=f"Contacto actualizado: {contact.full_name}",
        actor_id=actor_id,
    ))

    return contact


async def get_contact_timeline(
    db: AsyncSession, contact_id: uuid.UUID, tenant_id: uuid.UUID
) -> list[Any]:
    from app.models import Timeline as TimelineModel
    result = await db.execute(
        select(TimelineModel)
        .where(
            TimelineModel.contact_id == contact_id,
            TimelineModel.tenant_id == tenant_id,
        )
        .order_by(TimelineModel.created_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())
