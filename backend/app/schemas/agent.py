import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator


class AgentConfigResponse(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    industry: str
    enabled: bool
    model: str
    temperature: float
    system_prompt: str
    tools: list[str]
    total_conversations: int
    resolved_by_ai: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentConfigUpdate(BaseModel):
    enabled: bool | None = None
    model: str | None = None
    temperature: float | None = None
    system_prompt: str | None = None
    tools: list[str] | None = None

    @field_validator("temperature")
    @classmethod
    def temperature_range(cls, v: float | None) -> float | None:
        if v is not None and not (0.0 <= v <= 2.0):
            raise ValueError("temperature debe estar entre 0 y 2")
        return v


class AgentTestRequest(BaseModel):
    agent_name: str
    message: str


class AgentTestResponse(BaseModel):
    response: str
    latency_ms: int
