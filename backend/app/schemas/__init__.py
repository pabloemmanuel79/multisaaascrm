from app.schemas.auth import (
    AccessTokenResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TenantResponse,
    TokenResponse,
    UserResponse,
)
from app.schemas.contact import (
    ContactCreate,
    ContactListResponse,
    ContactResponse,
    ContactUpdate,
    TimelineEntryResponse,
)
from app.schemas.deal import (
    DealCreate,
    DealListResponse,
    DealResponse,
    DealStageUpdate,
    DealUpdate,
    PipelineResponse,
    PipelineStageData,
)
from app.schemas.conversation import (
    ConversationResponse,
    ConversationStatusUpdate,
    MessageResponse,
)
from app.schemas.dashboard import (
    AlertResponse,
    ChartsResponse,
    FeedItemResponse,
    KPIResponse,
)
from app.schemas.agent import (
    AgentConfigResponse,
    AgentConfigUpdate,
    AgentTestRequest,
    AgentTestResponse,
)
from app.schemas.tenant import TenantSettingsUpdate

__all__ = [
    # Auth
    "RegisterRequest", "LoginRequest", "TokenResponse", "UserResponse",
    "TenantResponse", "RefreshRequest", "AccessTokenResponse",
    # Contact
    "ContactCreate", "ContactUpdate", "ContactResponse", "ContactListResponse",
    "TimelineEntryResponse",
    # Deal
    "DealCreate", "DealUpdate", "DealResponse", "DealListResponse",
    "DealStageUpdate", "PipelineResponse", "PipelineStageData",
    # Conversation
    "ConversationResponse", "MessageResponse", "ConversationStatusUpdate",
    # Dashboard
    "KPIResponse", "AlertResponse", "FeedItemResponse", "ChartsResponse",
    # Agent
    "AgentConfigResponse", "AgentConfigUpdate", "AgentTestRequest", "AgentTestResponse",
    # Tenant
    "TenantSettingsUpdate",
]
