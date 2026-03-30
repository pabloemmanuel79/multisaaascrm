# AGENTS.md — Guía para agentes de Claude Code

> Este archivo define responsabilidades, límites y punto de entrada
> para cada agente que trabaja en AgentCRM. Léelo antes de escribir
> una sola línea de código.

---

## Orden de ejecución recomendado

```
1. Agente DB        → Todos dependen del schema
2. Agente Backend   → Paralelo con Agente IA
   Agente IA        → Paralelo con Backend
3. Agente Frontend  → Puede empezar con mocks mientras espera Backend
```

---

## Agente DB (Base de Datos)

**Zona de trabajo:** `/backend/app/models` y `/backend/alembic`

**Responsabilidad:** Crear todos los modelos SQLAlchemy y migraciones Alembic.
Los demás agentes DEPENDEN de que este agente termine primero.

**Stack:**
- SQLAlchemy 2.0 async con asyncpg
- Alembic para migraciones
- PostgreSQL 15

**Primer archivo:** `backend/app/models/__init__.py`

**Modelos a crear:**
- `Tenant` — multi-tenancy base
- `User` — autenticación y roles
- `Contact` — contacto CRM con custom_fields JSONB
- `Deal` — oportunidad comercial con custom_fields JSONB
- `Conversation` — hilo de conversación
- `Message` — mensaje individual
- `AgentConfig` — configuración de agentes IA por tenant

**Reglas:**
- Todos los modelos tienen `tenant_id` como FK para multi-tenancy
- Usar UUID como PK en todos los modelos
- `custom_fields` es JSONB con default `{}`
- Índices en: `tenant_id`, `created_at`, `status`, campos de búsqueda
- NUNCA toques `/frontend`

---

## Agente Backend

**Zona de trabajo:** `/backend`

**Responsabilidad:** Implementar todos los endpoints de CONTRACTS.md usando FastAPI.

**Stack:**
- FastAPI + Python 3.11
- SQLAlchemy async + asyncpg
- Redis para cache y sessions
- Celery para tareas asíncronas
- JWT con python-jose

**Primer archivo:** `backend/app/main.py`

**Referencia principal:** `CONTRACTS.md` — implementar TODOS los endpoints listados.

**Estructura a seguir:**
```
app/api/routes/
  auth.py        → /auth/*
  contacts.py    → /api/contacts/*
  deals.py       → /api/deals/*
  conversations.py → /api/conversations/*
  agents.py      → /api/agents/*
  dashboard.py   → /api/dashboard/*
  webhook.py     → /webhook/*
  onboarding.py  → /api/industries, /api/demo/seed
```

**Reglas:**
- Toda request autenticada valida `X-Tenant-ID` contra el JWT
- Usar `get_current_tenant` como dependency en todas las rutas protegidas
- Los schemas Pydantic van en `/backend/app/schemas/`
- La lógica de negocio va en `/backend/app/services/`
- NUNCA toques `/frontend`

---

## Agente IA

**Zona de trabajo:** `/backend/app/agents`

**Responsabilidad:** Implementar los agentes IA con LangGraph para cada industria.

**Stack:**
- LangChain + LangGraph
- GPT-4o como modelo base
- Herramientas custom para cada industria

**Primer archivo:** `backend/app/agents/base.py`

**Agentes a crear:**
```
agents/
  base.py          → BaseAgent (clase base con tools comunes)
  router.py        → Decide qué agente usar según el tenant
  healthcare/
    agent.py       → Agente para salud (citas, consultas, seguimiento)
  insurance/
    agent.py       → Agente para seguros (cotizaciones, siniestros)
  realestate/
    agent.py       → Agente inmobiliario (propiedades, visitas)
  education/
    agent.py       → Agente educativo (inscripciones, seguimiento)
```

**Punto de entrada:** Los agentes son invocados desde
`backend/app/api/routes/webhook.py` cuando llega un mensaje de WhatsApp.

**Interfaz requerida por Backend:**
```python
async def process_message(
    conversation_id: str,
    message: str,
    tenant: Tenant,
    contact: Contact,
) -> str:
    ...
```

**Reglas:**
- Cada agente tiene acceso a tools: buscar contacto, actualizar deal, crear nota
- El agente base maneja el contexto de conversación (últimos N mensajes)
- NUNCA toques `/frontend`

---

## Agente Frontend

**Zona de trabajo:** `/frontend`

**Responsabilidad:** Implementar toda la UI con Next.js 14 App Router.

**Stack:**
- Next.js 14 + TypeScript + Tailwind CSS
- Shadcn/ui para componentes base
- TanStack Query para fetching y cache
- Zustand para estado global
- Recharts para gráficos
- Framer Motion para animaciones

**Primer archivo:** `frontend/app/layout.tsx`

**Los tipos están en:** `frontend/types/index.ts` (basate en CONTRACTS.md)

**Referencia principal:** `CONTRACTS.md` — saber qué esperar del backend.

**Páginas a implementar:**
```
(auth)/login/page.tsx           → Login con email/password
(auth)/register/page.tsx        → Registro + selección de industria
(dashboard)/dashboard/page.tsx  → KPIs, gráficos, feed de actividad
(dashboard)/contacts/page.tsx   → Lista con filtros y búsqueda
(dashboard)/contacts/[id]/page.tsx → Detalle: timeline, deals, chat
(dashboard)/pipeline/page.tsx   → Kanban drag-and-drop
(dashboard)/conversations/page.tsx → Bandeja de conversaciones
(dashboard)/agents/page.tsx     → Config de agentes IA
(dashboard)/settings/page.tsx   → Config del tenant
```

**Mientras el backend no esté listo:** usar datos mock en `/lib/mock-data.ts`
con la misma estructura de tipos que define CONTRACTS.md.

**Reglas:**
- Todo fetch usa TanStack Query con `useQuery` / `useMutation`
- El cliente API está en `lib/api-client.ts` — un solo lugar para la base URL
- El store de auth está en `stores/auth.ts` — guarda token + tenant + user
- NUNCA toques `/backend`

---

## Archivos compartidos (no modificar sin consenso)

| Archivo          | Dueño         | Propósito                          |
|------------------|---------------|------------------------------------|
| `CONTRACTS.md`   | Arquitecto    | Fuente de verdad de la API         |
| `AGENTS.md`      | Arquitecto    | Este archivo                       |
| `README.md`      | Arquitecto    | Setup y documentación general      |
| `.env.example`   | Arquitecto    | Variables de entorno requeridas    |
