# Importar todos los modelos para que Alembic los detecte en autogenerate
# y para que las relaciones SQLAlchemy se resuelvan correctamente.

from app.models.tenant import Industry, Plan, Tenant
from app.models.user import Role, User
from app.models.contact import Contact, ContactStatus, LeadSource
from app.models.deal import Currency, Deal, DealStatus
from app.models.event import EntityType, Event, EventType
from app.models.conversation import Conversation, ConversationStatus
from app.models.message import Message, MessageRole, MessageType
from app.models.timeline import Timeline
from app.models.notification import Notification, NotificationType
from app.models.agent_config import AgentConfig

__all__ = [
    # Tenant
    "Tenant",
    "Industry",
    "Plan",
    # User
    "User",
    "Role",
    # Contact
    "Contact",
    "ContactStatus",
    "LeadSource",
    # Deal
    "Deal",
    "DealStatus",
    "Currency",
    # Event
    "Event",
    "EventType",
    "EntityType",
    # Conversation
    "Conversation",
    "ConversationStatus",
    # Message
    "Message",
    "MessageRole",
    "MessageType",
    # Timeline
    "Timeline",
    # Notification
    "Notification",
    "NotificationType",
    # AgentConfig
    "AgentConfig",
]
