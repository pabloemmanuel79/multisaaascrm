import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from jose import JWTError

from app.core.config import settings
from app.core.security import decode_token

logger = logging.getLogger(__name__)


# ─── Startup / Shutdown ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Verifica conexiones al iniciar, limpia al cerrar."""
    # Verificar DB
    try:
        from app.core.database import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("✓ PostgreSQL conectado")
    except Exception as e:
        logger.error(f"✗ PostgreSQL no disponible: {e}")

    # Verificar Redis
    try:
        from app.core.redis import get_redis
        r = await get_redis()
        await r.ping()
        logger.info("✓ Redis conectado")
    except Exception as e:
        logger.warning(f"⚠ Redis no disponible: {e}")

    yield

    # Cleanup
    from app.core.database import engine
    await engine.dispose()


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AgentCRM API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Middleware: set tenant_id en PostgreSQL para RLS ─────────────────────────

@app.middleware("http")
async def set_tenant_context(request, call_next):
    """
    Para requests autenticadas, el dependency get_current_user ya hace
    SET LOCAL app.current_tenant_id. Este middleware es solo para logging.
    """
    response = await call_next(request)
    return response


# ─── Routers ─────────────────────────────────────────────────────────────────

from app.api.routes import auth, contacts, deals, conversations, dashboard, agents, webhook, onboarding

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(contacts.router, prefix="/api/contacts", tags=["Contacts"])
app.include_router(deals.router, prefix="/api/deals", tags=["Deals"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["Conversations"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(agents.router, prefix="/api/agents", tags=["Agents"])
app.include_router(webhook.router, prefix="/webhook/whatsapp", tags=["Webhook"])
app.include_router(onboarding.router, prefix="/api", tags=["Onboarding"])


# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    checks: dict[str, Any] = {"status": "ok", "version": "0.1.0"}

    try:
        from app.core.database import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"
        checks["status"] = "degraded"

    try:
        from app.core.redis import get_redis
        r = await get_redis()
        await r.ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "error"

    return checks


# ─── WebSocket: dashboard live updates ───────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        # tenant_id → list[WebSocket]
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, tenant_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.setdefault(tenant_id, []).append(ws)

    def disconnect(self, tenant_id: str, ws: WebSocket) -> None:
        conns = self._connections.get(tenant_id, [])
        if ws in conns:
            conns.remove(ws)

    async def broadcast(self, tenant_id: str, data: dict) -> None:
        dead = []
        for ws in self._connections.get(tenant_id, []):
            try:
                await ws.send_text(json.dumps(data, default=str))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(tenant_id, ws)


ws_manager = ConnectionManager()


@app.websocket("/ws/dashboard")
async def ws_dashboard(websocket: WebSocket, token: str = ""):
    """
    WebSocket para actualizaciones en tiempo real del dashboard.
    Autenticación: /ws/dashboard?token={jwt}
    Eventos: kpi_update, new_conversation, deal_won
    """
    if not token:
        await websocket.close(code=4001)
        return

    try:
        payload = decode_token(token)
        tenant_id = payload.get("tenant_id")
        if not tenant_id:
            await websocket.close(code=4001)
            return
    except JWTError:
        await websocket.close(code=4001)
        return

    await ws_manager.connect(tenant_id, websocket)

    try:
        # Enviar KPIs iniciales
        try:
            from app.core.database import AsyncSessionLocal
            from app.services.dashboard_service import get_kpis
            import uuid
            async with AsyncSessionLocal() as db:
                kpis = await get_kpis(db, uuid.UUID(tenant_id))
            await websocket.send_text(json.dumps({
                "type": "kpi_update",
                "data": kpis,
            }, default=str))
        except Exception:
            pass

        # Mantener conexión y recibir pings
        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                if msg == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except asyncio.TimeoutError:
                # Enviar heartbeat
                try:
                    await websocket.send_text(json.dumps({"type": "heartbeat"}))
                except Exception:
                    break

    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(tenant_id, websocket)


# ─── Error handlers ───────────────────────────────────────────────────────────

@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Recurso no encontrado"},
    )


@app.exception_handler(500)
async def server_error_handler(request, exc):
    logger.error(f"Error interno: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Error interno del servidor"},
    )
