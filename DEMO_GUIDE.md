# AgentCRM — Guia del Demo de Inversion

## Credenciales de acceso por rubro

### Seguros
URL: http://localhost:3000
Email: admin@segurosguarani.com
Password: demo1234
Tenant: Seguros Guarani

### Salud
Email: admin@clinicasantarosa.com
Password: demo1234
Tenant: Clinica Santa Rosa

### Inmobiliaria
Email: admin@nanduti.com
Password: demo1234
Tenant: Inmobiliaria Nanduti

### Educacion
Email: admin@academiaprogreso.com
Password: demo1234
Tenant: Academia Progreso

---

## Script del demo (10 minutos)

### Minuto 1-2: El problema
"Hoy las pymes en Paraguay manejan sus clientes
por WhatsApp, papel y Excel. Pierden leads,
no hacen seguimiento, no tienen visibilidad."

### Minuto 3-4: El dashboard
- Mostrar el dashboard de Seguros Guarani
- Senalar los KPIs: polizas activas, conversion, ingresos
- Mostrar las alertas IA: "detectamos 5 renovaciones urgentes"
- Mostrar el feed en tiempo real

### Minuto 5-6: Los agentes IA en accion
- Abrir la pantalla de Conversaciones
- Mostrar un hilo donde el agente Cotizador
  recolecto todos los datos y genero una cotizacion solo
- "Esto paso a las 2am sin ningun humano involucrado"

### Minuto 7-8: El pipeline
- Mostrar el Kanban de polizas
- Arrastrar un deal de "Cotizado" a "Negociando"
- El sistema actualiza automaticamente
- "Cada movimiento queda registrado con timestamp y usuario"

### Minuto 9: El WOW moment
- Hacer click en "Cambiar industria"
- Seleccionar Salud
- "Miren como el sistema se transforma completamente"
- El sidebar cambia, la terminologia cambia,
  el pipeline muestra etapas medicas
- "Un solo producto, cualquier industria"

### Minuto 10: Los numeros
- Mercado Paraguay: 50.000+ pymes target
- Precio: USD 150-500/mes por tenant
- Costo infraestructura: USD 0.50/tenant/mes
- Margen bruto: 95%+
- "Estamos levantando USD 200K para escalar
  a 500 clientes en 12 meses"

---

## Como resetear el demo

```bash
POST http://localhost:8000/api/demo/reset
Header: X-Demo-Secret: demo-reset-secret-key
```

Esto borra y recarga todos los datos frescos para los 4 tenants.

---

## Comandos para correr el proyecto

```bash
# Prerequisitos
docker run -d -p 6379:6379 redis:alpine   # Redis

# Terminal 1 - Backend
cd backend
python -m venv venv
source venv/Scripts/activate              # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Editar .env con DATABASE_URL y SECRET_KEY
alembic upgrade head
python scripts/seed_all.py               # Carga datos de los 4 rubros
uvicorn app.main:app --reload --port 8000

# Terminal 2 - Frontend
cd frontend
npm install
cp .env.example .env.local
npm run dev

# Terminal 3 - Celery (tareas programadas, opcional)
cd backend
celery -A app.tasks.scheduler worker --loglevel=info
```

---

## Verificar que todo funciona

```bash
# Health check
curl http://localhost:8000/health

# Industrias disponibles
curl http://localhost:8000/api/industries

# Login Seguros
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@segurosguarani.com","password":"demo1234"}'

# Registrar nuevo tenant
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@agentcrm.com",
    "password": "Demo1234",
    "full_name": "Demo User",
    "tenant_name": "Demo Company",
    "industry": "insurance"
  }'
```

---

## Simulador de demo por consola

Para mostrar conversaciones de agentes sin necesitar WhatsApp:

```bash
cd backend
python -m app.agents.demo_simulator --industry insurance
python -m app.agents.demo_simulator --industry healthcare
python -m app.agents.demo_simulator --all --fast
```

---

## Documentacion de la API

Con el backend corriendo:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
