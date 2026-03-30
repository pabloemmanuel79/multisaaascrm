import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class KPIResponse(BaseModel):
    total_contacts: int
    new_contacts_month: int
    active_deals: int
    deals_won_month: int
    revenue_month: float
    conversion_rate: float
    active_conversations: int
    ai_resolution_rate: float


class AlertResponse(BaseModel):
    id: uuid.UUID
    type: str
    title: str
    message: str
    action_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class FeedItemResponse(BaseModel):
    id: uuid.UUID
    type: str
    description: str
    entity_id: uuid.UUID | None
    entity_type: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChartPoint(BaseModel):
    label: str
    value: float


class DashboardAreaPoint(BaseModel):
    day: str
    contactos: int
    conversaciones: int
    deals: int


class DashboardDonutPoint(BaseModel):
    name: str
    value: int
    color: str


class ChartsResponse(BaseModel):
    area: list[DashboardAreaPoint]
    donut: list[DashboardDonutPoint]


class DashboardSummaryResponse(BaseModel):
    kpis: KPIResponse
    charts: ChartsResponse
    alerts: list[dict[str, Any]]
    feed: list[dict[str, Any]]
