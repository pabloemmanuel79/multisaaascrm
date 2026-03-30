import uuid
from pydantic import BaseModel


class TenantResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    industry: str
    logo_url: str | None
    primary_color: str
    plan: str
    is_active: bool

    model_config = {"from_attributes": True}


class TenantSettingsUpdate(BaseModel):
    name: str | None = None
    logo_url: str | None = None
    primary_color: str | None = None
