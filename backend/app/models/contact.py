import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class LeadSource(str, enum.Enum):
    whatsapp = "whatsapp"
    instagram = "instagram"
    facebook = "facebook"
    referido = "referido"
    web = "web"
    otro = "otro"


class ContactStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class Contact(Base):
    __tablename__ = "contacts"
    __table_args__ = (
        Index("ix_contacts_tenant_id", "tenant_id"),
        Index("ix_contacts_tenant_status", "tenant_id", "status"),
        Index("ix_contacts_tenant_lead_source", "tenant_id", "lead_source"),
        Index("ix_contacts_phone", "phone_whatsapp"),
        Index("ix_contacts_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    document_number: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    phone_whatsapp: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lead_source: Mapped[LeadSource] = mapped_column(
        Enum(LeadSource, name="lead_source_enum"),
        nullable=False,
        default=LeadSource.otro,
    )
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    custom_fields: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[ContactStatus] = mapped_column(
        Enum(ContactStatus, name="contact_status_enum"),
        nullable=False,
        default=ContactStatus.active,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="contacts")  # noqa: F821
    assigned_agent: Mapped["User | None"] = relationship(  # noqa: F821
        "User", back_populates="assigned_contacts", foreign_keys=[assigned_agent_id]
    )
    deals: Mapped[list["Deal"]] = relationship(  # noqa: F821
        "Deal", back_populates="contact", cascade="all, delete-orphan"
    )
    conversations: Mapped[list["Conversation"]] = relationship(  # noqa: F821
        "Conversation", back_populates="contact", cascade="all, delete-orphan"
    )
    timeline_entries: Mapped[list["Timeline"]] = relationship(  # noqa: F821
        "Timeline", back_populates="contact", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Contact {self.full_name} ({self.phone_whatsapp})>"
