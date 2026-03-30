import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Currency(str, enum.Enum):
    PYG = "PYG"
    USD = "USD"
    ARS = "ARS"


class DealStatus(str, enum.Enum):
    open = "open"
    won = "won"
    lost = "lost"


class Deal(Base):
    __tablename__ = "deals"
    __table_args__ = (
        Index("ix_deals_tenant_id", "tenant_id"),
        Index("ix_deals_tenant_status", "tenant_id", "status"),
        Index("ix_deals_tenant_stage", "tenant_id", "stage"),
        Index("ix_deals_contact_id", "contact_id"),
        Index("ix_deals_created_at", "created_at"),
        Index("ix_deals_tenant_number", "tenant_id", "deal_number", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("contacts.id", ondelete="CASCADE"),
        nullable=False,
    )
    deal_number: Mapped[str] = mapped_column(String(20), nullable=False)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False, default=0)
    currency: Mapped[Currency] = mapped_column(
        Enum(Currency, name="currency_enum"), nullable=False, default=Currency.PYG
    )
    custom_fields: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    probability: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[DealStatus] = mapped_column(
        Enum(DealStatus, name="deal_status_enum"),
        nullable=False,
        default=DealStatus.open,
    )
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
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
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="deals")  # noqa: F821
    contact: Mapped["Contact"] = relationship("Contact", back_populates="deals")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Deal {self.deal_number} [{self.stage}] {self.status}>"
