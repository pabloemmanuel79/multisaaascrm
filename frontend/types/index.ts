/**
 * Tipos compartidos de AgentCRM.
 * Fuente de verdad: CONTRACTS.md
 * El Agente Frontend usa estos tipos en toda la aplicación.
 */

// ─── Enums ───────────────────────────────────────────────────────────────────

export type Industry = "healthcare" | "insurance" | "realestate" | "education";
export type Plan = "trial" | "starter" | "pro" | "enterprise";
export type Role = "admin" | "agent" | "viewer";
export type LeadSource = "whatsapp" | "instagram" | "facebook" | "referido" | "web" | "otro";
export type Currency = "PYG" | "USD" | "ARS";
export type DealStatus = "open" | "won" | "lost";
export type ConversationStatus = "active" | "waiting" | "human" | "closed";
export type MessageRole = "user" | "assistant";
export type MessageType = "text" | "image" | "document";
export type AlertType = "info" | "warning" | "error";
export type ActivityType =
  | "contact_created"
  | "deal_updated"
  | "message_received"
  | "deal_won";
export type EntityType = "contact" | "deal" | "conversation";

// ─── Core models ─────────────────────────────────────────────────────────────

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  industry: Industry;
  logo_url: string | null;
  primary_color: string;
  plan: Plan;
  is_active: boolean;
}

export interface User {
  id: string;
  tenant_id: string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
}

export interface Contact {
  id: string;
  tenant_id: string;
  full_name: string;
  document_number: string;
  phone_whatsapp: string;
  email: string | null;
  city: string | null;
  lead_source: LeadSource;
  assigned_agent_id: string | null;
  custom_fields: Record<string, unknown>;
  score: number;
  status: "active" | "inactive";
  created_at: string;
  updated_at: string;
}

export interface Deal {
  id: string;
  tenant_id: string;
  contact_id: string;
  deal_number: string;
  stage: string;
  title: string;
  value: number;
  currency: Currency;
  custom_fields: Record<string, unknown>;
  probability: number;
  status: DealStatus;
  start_date: string | null;
  end_date: string | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  contact_id: string;
  current_agent: string;
  status: ConversationStatus;
  last_message_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  message_type: MessageType;
  created_at: string;
}

// ─── Dashboard ───────────────────────────────────────────────────────────────

export interface DashboardKPIs {
  total_contacts: number;
  new_contacts_month: number;
  active_deals: number;
  deals_won_month: number;
  revenue_month: number;
  conversion_rate: number;
  active_conversations: number;
  ai_resolution_rate: number;
}

export interface ActivityItem {
  id: string;
  type: ActivityType;
  description: string;
  entity_id: string;
  entity_type: EntityType;
  created_at: string;
}

export interface Alert {
  id: string;
  type: AlertType;
  title: string;
  message: string;
  action_url: string | null;
  created_at: string;
}

export interface DashboardAreaPoint {
  day: string;
  contactos: number;
  conversaciones: number;
  deals: number;
}

export interface DashboardDonutPoint {
  name: string;
  value: number;
  color: string;
}

export interface DashboardCharts {
  area: DashboardAreaPoint[];
  donut: DashboardDonutPoint[];
}

export interface DashboardSummary {
  kpis: DashboardKPIs;
  charts: DashboardCharts;
  alerts: Alert[];
  feed: ActivityItem[];
}

// ─── Pipeline ────────────────────────────────────────────────────────────────

export interface PipelineStage {
  name: string;
  deals: Deal[];
  total_value: number;
  count: number;
}

export interface PipelineData {
  stages: PipelineStage[];
}

// ─── Agents ──────────────────────────────────────────────────────────────────

export interface AgentConfig {
  name: string;
  industry: Industry;
  enabled: boolean;
  model: string;
  temperature: number;
  system_prompt: string;
  tools: string[];
}

// ─── Onboarding ──────────────────────────────────────────────────────────────

export interface FieldDefinition {
  key: string;
  label: string;
  type: "text" | "number" | "date" | "select" | "boolean";
  options?: string[];
  required: boolean;
}

export interface IndustryTemplate {
  id: Industry;
  name: string;
  description: string;
  pipeline_stages: string[];
  custom_fields: FieldDefinition[];
  demo_available: boolean;
}

// ─── API responses ───────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  per_page: number;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  user: User;
  tenant: Tenant;
}

export interface ApiError {
  error: string;
  details?: unknown;
}

// ─── Contact detail (extended) ───────────────────────────────────────────────

export interface ContactDetail extends Contact {
  timeline: ActivityItem[];
  deals: Deal[];
  conversations: Conversation[];
}
