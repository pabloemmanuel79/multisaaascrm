import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel

from app.schemas.contact import ContactResponse


class DealCreate(BaseModel):
    contact_id: uuid.UUID
    stage: str
    title: str
    value: float = 0
    currency: str = "PYG"
    custom_fields: dict[str, Any] = {}
    start_date: date | None = None
    end_date: date | None = None


class DealUpdate(BaseModel):
    stage: str | None = None
    title: str | None = None
    value: float | None = None
    currency: str | None = None
    custom_fields: dict[str, Any] | None = None
    status: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    probability: int | None = None


class DealStageUpdate(BaseModel):
    stage: str


class DealResponse(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    contact_id: uuid.UUID
    deal_number: str
    stage: str
    title: str
    value: float
    currency: str
    custom_fields: dict[str, Any]
    probability: int
    status: str
    start_date: date | None
    end_date: date | None
    closed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DealListResponse(BaseModel):
    data: list[DealResponse]
    total: int


class PipelineStageData(BaseModel):
    name: str
    deals: list[DealResponse]
    total_value: float
    count: int


class PipelineResponse(BaseModel):
    stages: list[PipelineStageData]
