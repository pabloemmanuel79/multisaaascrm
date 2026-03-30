import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EventType(str, enum.Enum):
    contact_created = "contact_created"
    contact_updated = "contact_updated"
    deal_created = "deal_created"
    deal_updated = "deal_updated"
    deal_stage_changed = "deal_stage_changed"
    deal_won = "deal_won"
    deal_lost = "deal_lost"
    message_received = "message_received"
    message_sent = "message_sent"
    conversation_started = "conversation_started"
    conversation_closed = "conversation_closed"
    human_takeover = "human_takeover"
    note_added = "note_added"


class EntityType(str, enum.Enum):
    contact = "contact"
    deal = "deal"
    conversation = "conversation"


class Event(Base):
    """
    Log de auditoría global del tenant.
    Alimenta el feed de actividad del dashboard y los timelines.
    """
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_tenant_id", "tenant_id"),
        Index("ix_events_tenant_created", "tenant_id", "created_at"),
        Index("ix_events_entity", "entity_id", "entity_type"),
        Index("ix_events_type", "type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    type: Mapped[EventType] = mapped_column(
        Enum(EventType, name="event_type_enum"), nullable=False
    )
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    entity_type: Mapped[EntityType | None] = mapped_column(
        Enum(EntityType, name="entity_type_enum"), nullable=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    extra_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="events")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Event {self.type} on {self.entity_type}:{self.entity_id}>"
