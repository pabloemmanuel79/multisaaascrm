import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator


class ContactCreate(BaseModel):
    full_name: str
    document_number: str = ""
    phone_whatsapp: str
    email: str | None = None
    city: str | None = None
    lead_source: str = "otro"
    assigned_agent_id: uuid.UUID | None = None
    custom_fields: dict[str, Any] = {}
    notes: str | None = None

    @field_validator("lead_source")
    @classmethod
    def lead_source_valid(cls, v: str) -> str:
        valid = {"whatsapp", "instagram", "facebook", "referido", "web", "otro"}
        if v not in valid:
            raise ValueError(f"lead_source inválido. Opciones: {valid}")
        return v


class ContactUpdate(BaseModel):
    full_name: str | None = None
    document_number: str | None = None
    phone_whatsapp: str | None = None
    email: str | None = None
    city: str | None = None
    lead_source: str | None = None
    assigned_agent_id: uuid.UUID | None = None
    custom_fields: dict[str, Any] | None = None
    status: str | None = None
    notes: str | None = None
    score: int | None = None


class ContactResponse(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    full_name: str
    document_number: str
    phone_whatsapp: str
    email: str | None
    city: str | None
    lead_source: str
    assigned_agent_id: uuid.UUID | None
    custom_fields: dict[str, Any]
    score: int
    status: str
    notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContactListResponse(BaseModel):
    data: list[ContactResponse]
    total: int
    page: int
    per_page: int


class TimelineEntryResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    description: str
    entity_id: uuid.UUID | None
    entity_type: str | None
    actor_name: str | None
    metadata: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}
