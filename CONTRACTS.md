# CONTRACTS.md — AgentCRM

> Este archivo es la fuente de verdad entre frontend y backend.
> Ningún agente puede cambiar contratos sin actualizar este archivo.

## Stack

| Capa       | Tecnología                          | Puerto |
|------------|-------------------------------------|--------|
| Backend    | FastAPI Python 3.11                 | 8000   |
| Frontend   | Next.js 14 App Router + TypeScript  | 3000   |
| Base datos | PostgreSQL 15                       | 5432   |
| Cache      | Redis 7                             | 6379   |
| Workers    | Celery + Redis broker               | —      |

---

## Autenticación

- JWT Bearer token en header: `Authorization: Bearer {token}`
- Tenant detectado por header: `X-Tenant-ID` (UUID)
- Refresh token en cookie httpOnly: `refresh_token`
- Token de acceso expira en 30 minutos
- Refresh token expira en 7 días

---

## Tipos base compartidos

### Contact
```typescript
{
  id: string                  // UUID
  tenant_id: string           // UUID
  full_name: string
  document_number: string
  phone_whatsapp: string
  email: string | null
  city: string | null
  lead_source: "whatsapp" | "instagram" | "facebook" | "referido" | "web" | "otro"
  assigned_agent_id: string | null  // UUID del usuario asignado
  custom_fields: Record<string, any>
  score: number               // 0-100, calculado por IA
  status: "active" | "inactive"
  created_at: string          // ISO datetime
  updated_at: string          // ISO datetime
}
```

### Deal
```typescript
{
  id: string                  // UUID
  tenant_id: string           // UUID
  contact_id: string          // UUID
  deal_number: string         // auto-generado: DEAL-0001
  stage: string               // varía por industria (ver IndustryTemplate)
  title: string
  value: number
  currency: "PYG" | "USD" | "ARS"
  custom_fields: Record<string, any>
  probability: number         // 0-100, calculado por IA
  status: "open" | "won" | "lost"
  start_date: string | null   // ISO date
  end_date: string | null     // ISO date
  created_at: string          // ISO datetime
}
```

### Tenant
```typescript
{
  id: string                  // UUID
  name: string
  slug: string                // único, URL-friendly
  industry: "healthcare" | "insurance" | "realestate" | "education"
  logo_url: string | null
  primary_color: string       // hex: #3B82F6
  plan: "trial" | "starter" | "pro" | "enterprise"
  is_active: boolean
}
```

### User
```typescript
{
  id: string                  // UUID
  tenant_id: string           // UUID
  email: string
  full_name: string
  role: "admin" | "agent" | "viewer"
  is_active: boolean
}
```

### Conversation
```typescript
{
  id: string                  // UUID
  contact_id: string          // UUID
  current_agent: string       // nombre del agente IA activo
  status: "active" | "waiting" | "human" | "closed"
  last_message_at: string     // ISO datetime
}
```

### Message
```typescript
{
  id: string                  // UUID
  conversation_id: string     // UUID
  role: "user" | "assistant"
  content: string
  message_type: "text" | "image" | "document"
  created_at: string          // ISO datetime
}
```

### DashboardKPIs
```typescript
{
  total_contacts: number
  new_contacts_month: number
  active_deals: number
  deals_won_month: number
  revenue_month: number
  conversion_rate: number     // 0-100
  active_conversations: number
  ai_resolution_rate: number  // 0-100
}
```

### IndustryTemplate
```typescript
{
  id: "healthcare" | "insurance" | "realestate" | "education"
  name: string
  description: string
  pipeline_stages: string[]
  custom_fields: FieldDefinition[]
  demo_available: boolean
}
```

### PipelineData
```typescript
{
  stages: {
    name: string
    deals: Deal[]
    total_value: number
    count: number
  }[]
}
```

### AgentConfig
```typescript
{
  name: string
  industry: string
  enabled: boolean
  model: string
  temperature: number
  system_prompt: string
  tools: string[]
}
```

### ActivityItem
```typescript
{
  id: string
  type: "contact_created" | "deal_updated" | "message_received" | "deal_won"
  description: string
  entity_id: string
  entity_type: "contact" | "deal" | "conversation"
  created_at: string
}
```

### Alert
```typescript
{
  id: string
  type: "info" | "warning" | "error"
  title: string
  message: string
  action_url: string | null
  created_at: string
}
```

---

## Endpoints confirmados

### AUTH

```
POST /auth/register
Body:    { email, password, full_name, tenant_name, industry }
Returns: { access_token, refresh_token, user: User, tenant: Tenant }

POST /auth/login
Body:    { email, password }
Returns: { access_token, refresh_token, user: User, tenant: Tenant }

POST /auth/refresh
Cookie:  refresh_token
Returns: { access_token }

GET  /auth/me
Auth:    Bearer token
Returns: User
```

### ONBOARDING

```
GET  /api/industries
Returns: IndustryTemplate[]

POST /api/demo/seed
Body:    { industry }
Auth:    Bearer token
Returns: { message: "Datos de demo cargados exitosamente" }
```

### CONTACTS

```
GET  /api/contacts
Auth:    Bearer token
Query:   page=1, per_page=20, search?, status?, lead_source?
Returns: { data: Contact[], total, page, per_page }

POST /api/contacts
Auth:    Bearer token
Body:    Omit<Contact, "id"|"tenant_id"|"score"|"created_at"|"updated_at">
Returns: Contact

GET  /api/contacts/:id
Auth:    Bearer token
Returns: Contact & { timeline: ActivityItem[], deals: Deal[], conversations: Conversation[] }

PUT  /api/contacts/:id
Auth:    Bearer token
Body:    Partial<Contact>
Returns: Contact
```

### DEALS

```
GET  /api/deals
Auth:    Bearer token
Query:   page=1, per_page=20, status?, stage?
Returns: { data: Deal[], total }

POST /api/deals
Auth:    Bearer token
Body:    Omit<Deal, "id"|"tenant_id"|"deal_number"|"probability"|"created_at">
Returns: Deal

PUT  /api/deals/:id/stage
Auth:    Bearer token
Body:    { stage: string }
Returns: Deal

GET  /api/deals/pipeline
Auth:    Bearer token
Returns: PipelineData
```

### CONVERSATIONS

```
GET  /api/conversations
Auth:    Bearer token
Query:   status?, page=1, per_page=20
Returns: Conversation[]

GET  /api/conversations/:id/messages
Auth:    Bearer token
Returns: Message[]

POST /api/conversations/:id/takeover
Auth:    Bearer token
Returns: { status: "human" }

POST /api/conversations/:id/restore
Auth:    Bearer token
Returns: { status: "active" }
```

### AGENTS

```
GET  /api/agents/config
Auth:    Bearer token
Returns: AgentConfig[]

PUT  /api/agents/config/:name
Auth:    Bearer token
Body:    Partial<AgentConfig>
Returns: AgentConfig

POST /api/agents/test
Auth:    Bearer token
Body:    { agent_name: string, message: string }
Returns: { response: string, latency_ms: number }
```

### DASHBOARD

```
GET /api/dashboard/kpis
Auth:    Bearer token
Returns: DashboardKPIs

GET /api/dashboard/charts
Auth:    Bearer token
Returns: ChartsData

GET /api/dashboard/alerts
Auth:    Bearer token
Returns: Alert[]

GET /api/dashboard/feed
Auth:    Bearer token
Returns: ActivityItem[]

WS  /ws/dashboard
Auth:    token query param: /ws/dashboard?token={jwt}
Events:  { type: "kpi_update"|"new_conversation"|"deal_won", data: any }
```

### WEBHOOK

```
POST /webhook/whatsapp
Body:    Meta webhook payload
Returns: { status: "ok" }

GET  /webhook/whatsapp
Query:   hub.mode, hub.verify_token, hub.challenge
Returns: hub.challenge (verificación Meta)
```

---

## Códigos de error estándar

| Código | Body                                   |
|--------|----------------------------------------|
| 400    | `{ "error": "mensaje descriptivo" }`   |
| 401    | `{ "error": "No autenticado" }`        |
| 403    | `{ "error": "Sin permisos" }`          |
| 404    | `{ "error": "Recurso no encontrado" }` |
| 422    | `{ "error": "Datos de entrada inválidos", "details": [...] }` |
| 500    | `{ "error": "Error interno del servidor" }` |

---

## Headers requeridos en todas las requests autenticadas

```
Authorization: Bearer {access_token}
X-Tenant-ID: {tenant_uuid}
Content-Type: application/json
```
