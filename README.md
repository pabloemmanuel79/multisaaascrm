# AgentCRM

SaaS CRM multi-tenant con agentes IA nativos, adaptable a 4 rubros:
**Salud · Seguros · Inmobiliaria · Educación**

---

## Requisitos

- Python 3.11+
- Node.js 18+
- PostgreSQL 15
- Redis 7
- Docker (opcional)

---

## Setup rápido

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Editar .env con tus credenciales

# Crear base de datos
createdb agentcrm

# Correr migraciones
alembic upgrade head

# Iniciar servidor
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
# Editar .env.local

npm run dev  # Puerto 3000
```

### Con Docker Compose

```bash
docker-compose up -d
```

---

## Estructura del proyecto

```
agentcrm/
├── backend/           # FastAPI Python 3.11
│   ├── app/
│   │   ├── api/routes/    # Endpoints REST
│   │   ├── agents/        # Agentes IA por industria
│   │   ├── core/          # Config, seguridad, DB
│   │   ├── models/        # SQLAlchemy ORM
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Lógica de negocio
│   │   └── tasks/         # Celery tasks
│   └── alembic/           # Migraciones DB
├── frontend/          # Next.js 14 TypeScript
│   ├── app/           # App Router pages
│   ├── components/    # Componentes React
│   ├── lib/           # Utilities y API client
│   ├── stores/        # Zustand stores
│   └── types/         # TypeScript types
├── CONTRACTS.md       # Contratos API frontend ↔ backend
└── AGENTS.md          # Guía para agentes de desarrollo
```

---

## Rubros disponibles

| Rubro          | Pipeline stages                                        |
|----------------|--------------------------------------------------------|
| Salud          | Consulta → Diagnóstico → Tratamiento → Seguimiento    |
| Seguros        | Prospecto → Cotización → Propuesta → Cierre → Póliza  |
| Inmobiliaria   | Interesado → Visita → Propuesta → Negociación → Cierre|
| Educación      | Interesado → Inscripción → Matrícula → Cursando → Egresado |

---

## Variables de entorno

Ver `.env.example` para la lista completa de variables requeridas.

---

## Documentación API

Con el backend corriendo:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Contratos y arquitectura

- Ver `CONTRACTS.md` para los tipos y endpoints de la API
- Ver `AGENTS.md` para guía de desarrollo por agente
