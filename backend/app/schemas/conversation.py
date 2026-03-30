import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ConversationResponse(BaseModel):
    id: uuid.UUID
    contact_id: uuid.UUID
    current_agent: str
    status: str
    last_message_at: datetime
    human_agent_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    message_type: str
    media_url: str | None
    metadata: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationStatusUpdate(BaseModel):
    status: str
