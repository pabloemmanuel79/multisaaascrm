"""Initial schema — todas las tablas + RLS

Revision ID: 0001
Revises:
Create Date: 2026-03-28

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ──────────────────────────────────────────────────────────────
    # ENUMS
    # ──────────────────────────────────────────────────────────────
    # Enums are created automatically by op.create_table (create_type=True on first use)

    # ──────────────────────────────────────────────────────────────
    # FUNCIÓN HELPER para RLS
    # ──────────────────────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION current_tenant_id() RETURNS uuid AS $$
            SELECT NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid
        $$ LANGUAGE sql STABLE;
    """)

    # ──────────────────────────────────────────────────────────────
    # TABLA: tenants
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("industry", sa.Enum("healthcare", "insurance", "realestate", "education", name="industry_enum", create_type=True), nullable=False),
        sa.Column("logo_url", sa.String(500), nullable=True),
        sa.Column("primary_color", sa.String(7), nullable=False, server_default="#3B82F6"),
        sa.Column("plan", sa.Enum("trial", "starter", "pro", "enterprise", name="plan_enum", create_type=True), nullable=False, server_default="trial"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_tenants_slug", "tenants", ["slug"], unique=True)

    # ──────────────────────────────────────────────────────────────
    # TABLA: users
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.Enum("admin", "agent", "viewer", name="role_enum", create_type=True), nullable=False, server_default="agent"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_tenant_id", "users", ["tenant_id"])
    op.create_index("ix_users_tenant_email", "users", ["tenant_id", "email"], unique=True)

    # ──────────────────────────────────────────────────────────────
    # TABLA: contacts
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "contacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("document_number", sa.String(50), nullable=False, server_default=""),
        sa.Column("phone_whatsapp", sa.String(30), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("lead_source", sa.Enum("whatsapp","instagram","facebook","referido","web","otro", name="lead_source_enum", create_type=True), nullable=False, server_default="otro"),
        sa.Column("assigned_agent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("custom_fields", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.Enum("active","inactive", name="contact_status_enum", create_type=True), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_contacts_tenant_id", "contacts", ["tenant_id"])
    op.create_index("ix_contacts_tenant_status", "contacts", ["tenant_id", "status"])
    op.create_index("ix_contacts_tenant_lead_source", "contacts", ["tenant_id", "lead_source"])
    op.create_index("ix_contacts_phone", "contacts", ["phone_whatsapp"])
    op.create_index("ix_contacts_created_at", "contacts", ["created_at"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: deals
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "deals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("deal_number", sa.String(20), nullable=False),
        sa.Column("stage", sa.String(100), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("value", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.Enum("PYG","USD","ARS", name="currency_enum", create_type=True), nullable=False, server_default="PYG"),
        sa.Column("custom_fields", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("probability", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.Enum("open","won","lost", name="deal_status_enum", create_type=True), nullable=False, server_default="open"),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_deals_tenant_id", "deals", ["tenant_id"])
    op.create_index("ix_deals_tenant_status", "deals", ["tenant_id", "status"])
    op.create_index("ix_deals_tenant_stage", "deals", ["tenant_id", "stage"])
    op.create_index("ix_deals_contact_id", "deals", ["contact_id"])
    op.create_index("ix_deals_created_at", "deals", ["created_at"])
    op.create_index("ix_deals_tenant_number", "deals", ["tenant_id", "deal_number"], unique=True)

    # ──────────────────────────────────────────────────────────────
    # TABLA: events
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.Enum("contact_created","contact_updated","deal_created","deal_updated","deal_stage_changed","deal_won","deal_lost","message_received","message_sent","conversation_started","conversation_closed","human_takeover","note_added", name="event_type_enum", create_type=True), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_type", sa.Enum("contact","deal","conversation", name="entity_type_enum", create_type=True), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("extra_data", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_events_tenant_id", "events", ["tenant_id"])
    op.create_index("ix_events_tenant_created", "events", ["tenant_id", "created_at"])
    op.create_index("ix_events_entity", "events", ["entity_id", "entity_type"])
    op.create_index("ix_events_type", "events", ["type"])
    op.create_index("ix_events_created_at", "events", ["created_at"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: conversations
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("current_agent", sa.String(100), nullable=False, server_default="BaseAgent"),
        sa.Column("status", sa.Enum("active","waiting","human","closed", name="conversation_status_enum", create_type=True), nullable=False, server_default="active"),
        sa.Column("last_message_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("human_agent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("extra_data", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_conversations_tenant_id", "conversations", ["tenant_id"])
    op.create_index("ix_conversations_tenant_status", "conversations", ["tenant_id", "status"])
    op.create_index("ix_conversations_contact_id", "conversations", ["contact_id"])
    op.create_index("ix_conversations_last_message", "conversations", ["last_message_at"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: messages
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.Enum("user","assistant", name="message_role_enum", create_type=True), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("message_type", sa.Enum("text","image","document", name="message_type_enum", create_type=True), nullable=False, server_default="text"),
        sa.Column("media_url", sa.String(500), nullable=True),
        sa.Column("extra_data", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_messages_conversation_id", "messages", ["conversation_id"])
    op.create_index("ix_messages_tenant_id", "messages", ["tenant_id"])
    op.create_index("ix_messages_created_at", "messages", ["created_at"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: timeline
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "timeline",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_type", sa.String(50), nullable=True),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_name", sa.String(255), nullable=True),
        sa.Column("extra_data", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_timeline_contact_id", "timeline", ["contact_id"])
    op.create_index("ix_timeline_tenant_id", "timeline", ["tenant_id"])
    op.create_index("ix_timeline_contact_created", "timeline", ["contact_id", "created_at"])
    op.create_index("ix_timeline_event_type", "timeline", ["event_type"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: notifications
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.Enum("info","warning","error", name="notification_type_enum", create_type=True), nullable=False, server_default="info"),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("action_url", sa.String(500), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_tenant_id", "notifications", ["tenant_id"])
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "is_read"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])

    # ──────────────────────────────────────────────────────────────
    # TABLA: agent_configs
    # ──────────────────────────────────────────────────────────────
    op.create_table(
        "agent_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("industry", sa.String(50), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("model", sa.String(100), nullable=False, server_default="gpt-4o"),
        sa.Column("temperature", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("system_prompt", sa.Text(), nullable=False, server_default=""),
        sa.Column("tools", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("total_conversations", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("resolved_by_ai", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agent_configs_tenant_id", "agent_configs", ["tenant_id"])
    op.create_index("ix_agent_configs_tenant_name", "agent_configs", ["tenant_id", "name"], unique=True)

    # ──────────────────────────────────────────────────────────────
    # TRIGGERS: updated_at automático
    # ──────────────────────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    for table in ["tenants", "users", "contacts", "deals", "conversations", "agent_configs"]:
        op.execute(f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION update_updated_at();
        """)

    # ──────────────────────────────────────────────────────────────
    # ROW LEVEL SECURITY (RLS)
    # Todas las tablas tenant-scoped quedan protegidas.
    # El backend establece: SET LOCAL app.current_tenant_id = '{uuid}'
    # antes de cada query autenticada.
    # ──────────────────────────────────────────────────────────────
    rls_tables = [
        ("users",          "tenant_id"),
        ("contacts",       "tenant_id"),
        ("deals",          "tenant_id"),
        ("events",         "tenant_id"),
        ("conversations",  "tenant_id"),
        ("messages",       "tenant_id"),
        ("timeline",       "tenant_id"),
        ("notifications",  "tenant_id"),
        ("agent_configs",  "tenant_id"),
    ]

    for table, col in rls_tables:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        # Política SELECT/INSERT/UPDATE/DELETE: solo filas del tenant activo
        op.execute(f"""
            CREATE POLICY tenant_isolation ON {table}
            USING ({col} = current_tenant_id())
            WITH CHECK ({col} = current_tenant_id());
        """)
        # Bypass para el rol de la app (service role)
        # En producción crear un rol 'agentcrm_app' con BYPASSRLS
        # Para desarrollo, el superuser ignora RLS por defecto.

    # ──────────────────────────────────────────────────────────────
    # FUNCIÓN: auto deal_number por tenant
    # ──────────────────────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION generate_deal_number(p_tenant_id uuid)
        RETURNS text AS $$
        DECLARE
            next_num integer;
        BEGIN
            SELECT COALESCE(MAX(CAST(SUBSTRING(deal_number FROM 6) AS integer)), 0) + 1
            INTO next_num
            FROM deals
            WHERE tenant_id = p_tenant_id;
            RETURN 'DEAL-' || LPAD(next_num::text, 4, '0');
        END;
        $$ LANGUAGE plpgsql;
    """)


def downgrade() -> None:
    # Eliminar políticas RLS
    rls_tables = [
        "users", "contacts", "deals", "events",
        "conversations", "messages", "timeline",
        "notifications", "agent_configs",
    ]
    for table in rls_tables:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table};")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    # Eliminar triggers
    for table in ["tenants", "users", "contacts", "deals", "conversations", "agent_configs"]:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_updated_at ON {table};")

    op.execute("DROP FUNCTION IF EXISTS update_updated_at();")
    op.execute("DROP FUNCTION IF EXISTS generate_deal_number(uuid);")
    op.execute("DROP FUNCTION IF EXISTS current_tenant_id();")

    # Eliminar tablas en orden inverso a las FK
    for table in [
        "agent_configs", "notifications", "timeline",
        "messages", "conversations", "events",
        "deals", "contacts", "users", "tenants",
    ]:
        op.drop_table(table)

    # Eliminar enums
    for enum_name in [
        "notification_type_enum", "message_type_enum", "message_role_enum",
        "conversation_status_enum", "entity_type_enum", "event_type_enum",
        "deal_status_enum", "currency_enum", "contact_status_enum",
        "lead_source_enum", "role_enum", "plan_enum", "industry_enum",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {enum_name};")
