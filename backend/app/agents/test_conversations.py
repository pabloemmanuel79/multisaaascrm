"""
Script de prueba de conversaciones completas para cada agente.
Simula el flujo completo sin necesitar WhatsApp real ni DB real.

Uso:
    python -m app.agents.test_conversations --agent quoter
    python -m app.agents.test_conversations --agent claims
    python -m app.agents.test_conversations --agent receptionist
    python -m app.agents.test_conversations --agent qualifier
    python -m app.agents.test_conversations --agent admissions
    python -m app.agents.test_conversations --agent all
    python -m app.agents.test_conversations --agent edge_cases

Opciones:
    --no-llm    Deshabilita llamadas reales a OpenAI (usa respuestas del estado machine)
    --verbose   Muestra estado Redis en cada paso
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import textwrap
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# ─── Mocks ───────────────────────────────────────────────────────────────────

class MockRedis:
    """Redis en memoria para tests sin infraestructura."""
    def __init__(self):
        self._store: dict = {}

    async def get(self, key: str):
        return self._store.get(key)

    async def setex(self, key: str, ttl: int, value: str):
        self._store[key] = value

    async def delete(self, *keys: str):
        for k in keys:
            self._store.pop(k, None)

    async def keys(self, pattern: str) -> list:
        import fnmatch
        return [k for k in self._store if fnmatch.fnmatch(k, pattern.replace("*", "?*"))]

    async def ping(self):
        return True


_mock_redis = MockRedis()


async def _patch_redis():
    """Parcha las funciones de Redis para usar el mock en memoria."""
    import app.core.redis as redis_module
    import json

    async def mock_cache_get(key: str):
        val = await _mock_redis.get(key)
        return json.loads(val) if val else None

    async def mock_cache_set(key: str, value: Any, ttl: int = 300):
        await _mock_redis.setex(key, ttl, json.dumps(value, default=str))

    async def mock_cache_delete(key: str):
        await _mock_redis.delete(key)

    redis_module.cache_get = mock_cache_get
    redis_module.cache_set = mock_cache_set
    redis_module.cache_delete = mock_cache_delete
    redis_module.cache_delete_pattern = lambda p: None


# ─── Tenant / Contact Mocks ───────────────────────────────────────────────────

import uuid as _uuid


def _make_tenant(industry: str = "insurance") -> MagicMock:
    t = MagicMock()
    t.id = _uuid.UUID("00000000-0000-0000-0000-000000000001")
    t.name = {
        "insurance": "Seguros Progreso",
        "healthcare": "Clínica San Lucas",
        "realestate": "Inmobiliaria Progreso",
        "education": "Instituto ITP",
    }.get(industry, "Demo Tenant")
    t.industry = MagicMock()
    t.industry.value = industry
    t.agent_config = {}
    return t


def _make_contact(name: str = "Test Usuario") -> MagicMock:
    c = MagicMock()
    c.id = _uuid.UUID("00000000-0000-0000-0000-000000000002")
    c.full_name = name
    c.phone_whatsapp = "+595981234567"
    c.email = "test@test.com"
    c.assigned_agent_id = None
    c.score = 0
    return c


# ─── Runner ───────────────────────────────────────────────────────────────────

COLORS = {
    "user": "\033[94m",      # Azul
    "agent": "\033[92m",     # Verde
    "system": "\033[90m",    # Gris
    "title": "\033[93m",     # Amarillo
    "ok": "\033[92m",        # Verde
    "error": "\033[91m",     # Rojo
    "reset": "\033[0m",
}

def _print_user(msg: str):
    print(f"\n{COLORS['user']}👤 Cliente: {msg}{COLORS['reset']}")

def _print_agent(name: str, msg: str):
    wrapped = textwrap.fill(msg, width=70, subsequent_indent="          ")
    print(f"{COLORS['agent']}🤖 {name}: {wrapped}{COLORS['reset']}")

def _print_system(msg: str):
    print(f"{COLORS['system']}  ── {msg}{COLORS['reset']}")

def _print_title(title: str):
    print(f"\n{COLORS['title']}{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}{COLORS['reset']}")


async def run_conversation(
    agent_class,
    industry: str,
    conversation: list[str],
    agent_name: str = "",
    verbose: bool = False,
) -> list[str]:
    """
    Ejecuta una conversación completa con un agente y retorna las respuestas.
    """
    await _patch_redis()

    tenant = _make_tenant(industry)
    contact = _make_contact()
    conv_id = str(_uuid.uuid4())

    config = {
        "model": "gpt-4o",
        "temperature": 0.7,
        "system_prompt": f"Agente de {industry}",
    }
    agent = agent_class(tenant_id=str(tenant.id), config=config)

    responses = []
    for msg in conversation:
        _print_user(msg)
        start = time.time()

        response = await agent.process_message(
            conversation_id=conv_id,
            message=msg,
            tenant=tenant,
            contact=contact,
            db=None,
        )

        elapsed = int((time.time() - start) * 1000)
        _print_agent(agent_name or agent.AGENT_NAME, response)
        _print_system(f"{elapsed}ms")
        responses.append(response)

        if verbose:
            state = await agent.get_collection_state(
                type("ctx", (), {
                    "tenant_id": str(tenant.id),
                    "conversation_id": conv_id,
                })()
            )
            if state:
                _print_system(f"Estado Redis: step={state.get('step')} data={state.get('data', {})}")

        await asyncio.sleep(0.1)

    return responses


# ─── Scripts de conversación ──────────────────────────────────────────────────

CONVERSATIONS: dict[str, dict] = {
    "quoter": {
        "title": "Insurance — QuoterAgent: Cotización de seguro de auto",
        "industry": "insurance",
        "agent": "QuoterAgent",
        "messages": [
            "Hola, quiero cotizar un seguro para mi auto",
            "Es una Toyota Hilux",
            "Del 2021",
            "Tengo 35 años",
            "Sí, me interesa. Procedemos",
        ],
        "assertions": [
            lambda r: "seguro" in r.lower() or "tipo" in r.lower(),
            lambda r: "año" in r.lower() or "modelo" in r.lower() or "vehículo" in r.lower(),
            lambda r: any(w in r.lower() for w in ["edad", "años", "persona"]),
            lambda r: any(c in r for c in ["Gs.", "gs.", "prima", "cotización"]),
            lambda r: any(w in r.lower() for w in ["confirmado", "creado", "deal", "asesor", "procedemos"]),
        ],
    },
    "claims": {
        "title": "Insurance — ClaimsAgent: Reporte de siniestro",
        "industry": "insurance",
        "agent": "ClaimsAgent",
        "messages": [
            "Hola, tuve un accidente con mi auto",
            "No, gracias a Dios no hubo heridos",
            "Fue hoy a las 14hs en la Av. Eusebio Ayala",
            "Choqué con otro vehículo en una intersección. El otro auto giró sin señal",
        ],
        "assertions": [
            lambda r: any(w in r.lower() for w in ["lamento", "pena", "disculpá", "acompañar", "herido"]),
            lambda r: any(w in r.lower() for w in ["fecha", "cuándo", "hora", "ocurrió"]),
            lambda r: any(w in r.lower() for w in ["descripción", "cómo", "qué pasó", "detallá"]),
            lambda r: any(w in r.lower() for w in ["número", "caso", "sin-", "expediente", "registrado"]),
        ],
    },
    "receptionist": {
        "title": "Healthcare — ReceptionistAgent: Agenda de turno",
        "industry": "healthcare",
        "agent": "ReceptionistAgent",
        "messages": [
            "Hola, quiero sacar un turno médico",
            "Cardiología",
            "No tengo obra social, es particular",
            "Mañana a la mañana si es posible",
            "Sí, confirmo",
        ],
        "assertions": [
            lambda r: any(w in r.lower() for w in ["especialidad", "especialista", "médico"]),
            lambda r: any(w in r.lower() for w in ["obra social", "seguro", "cobertura", "particular"]),
            lambda r: any(w in r.lower() for w in ["fecha", "horario", "día", "cuándo"]),
            lambda r: any(w in r.lower() for w in ["turno", "horario", "disponible", "podemos"]),
            lambda r: any(w in r.lower() for w in ["confirmado", "reservado", "agendado", "turno"]),
        ],
    },
    "qualifier": {
        "title": "RealEstate — QualifierAgent: Búsqueda de propiedad",
        "industry": "realestate",
        "agent": "QualifierAgent",
        "messages": [
            "Buenas, estoy buscando un apartamento para comprar",
            "Tengo presupuesto de 100.000 dólares",
            "Prefiero zona Villa Morra o Carmelitas",
            "Dos dormitorios",
            "En los próximos 3 meses",
        ],
        "assertions": [
            lambda r: any(w in r.lower() for w in ["presupuesto", "cuánto", "monto", "operación"]),
            lambda r: any(w in r.lower() for w in ["zona", "barrio", "sector", "área"]),
            lambda r: any(w in r.lower() for w in ["dormitorios", "ambiente", "habitaciones", "cuartos"]),
            lambda r: any(w in r.lower() for w in ["urgencia", "cuándo", "plazo", "tiempo"]),
            lambda r: any(w in r.lower() for w in ["opciones", "propiedades", "resultado", "perfil"]),
        ],
    },
    "admissions": {
        "title": "Education — AdmissionsAgent: Inscripción a carrera",
        "industry": "education",
        "agent": "AdmissionsAgent",
        "messages": [
            "Hola, quiero información sobre la carrera de Sistemas",
            "Me interesa la modalidad virtual",
            "Turno noche si tienen",
            "Sí, quiero inscribirme",
        ],
        "assertions": [
            lambda r: any(w in r.lower() for w in ["modalidad", "presencial", "virtual", "híbrido"]),
            lambda r: any(w in r.lower() for w in ["turno", "horario", "mañana", "tarde", "noche"]),
            lambda r: any(w in r.lower() for w in ["confirmar", "proceder", "inscripción", "registro"]),
            lambda r: any(w in r.lower() for w in ["inscripto", "arancel", "cuota", "asesor", "confirmado"]),
        ],
    },
    "edge_cases": {
        "title": "Edge Cases — Manejo de casos especiales",
        "industry": "insurance",
        "agent": "AcquisitionAgent",
        "messages": [
            "[audio]",
            "[image]",
            "Mba'éichapa, che seguro ndaipori",
            "Ya me tienen harto, nunca me ayudan con nada",
            "Quiero hablar con un asesor humano por favor",
        ],
        "assertions": [
            lambda r: "texto" in r.lower() or "escribir" in r.lower(),
            lambda r: "imagen" in r.lower() or "descripción" in r.lower() or "foto" in r.lower(),
            lambda r: "español" in r.lower() or "aguijé" in r.lower(),
            lambda r: any(w in r.lower() for w in ["disculpá", "lamento", "entiendo", "asesor"]),
            lambda r: any(w in r.lower() for w in ["asesor", "pasarte", "humano", "persona"]),
        ],
    },
}


async def run_test(
    test_name: str, verbose: bool = False, no_llm: bool = False
) -> bool:
    """Corre un test y retorna True si pasa todas las assertions."""
    if test_name not in CONVERSATIONS:
        print(f"{COLORS['error']}Test '{test_name}' no encontrado.{COLORS['reset']}")
        print(f"Disponibles: {', '.join(CONVERSATIONS.keys())}")
        return False

    cfg = CONVERSATIONS[test_name]
    _print_title(cfg["title"])

    # Cargar el agente correcto
    industry = cfg["industry"]
    agent_name = cfg["agent"]

    try:
        agent_class = _load_agent(industry, agent_name)
    except Exception as e:
        print(f"{COLORS['error']}Error cargando {agent_name}: {e}{COLORS['reset']}")
        return False

    if no_llm:
        _patch_llm(agent_class)

    responses = await run_conversation(
        agent_class=agent_class,
        industry=industry,
        conversation=cfg["messages"],
        agent_name=agent_name,
        verbose=verbose,
    )

    # Verificar assertions
    assertions = cfg.get("assertions", [])
    passed = 0
    failed = 0

    print(f"\n{COLORS['system']}── Resultados ──{COLORS['reset']}")
    for i, (response, assertion) in enumerate(zip(responses, assertions)):
        try:
            ok = assertion(response)
        except Exception:
            ok = False

        if ok:
            print(f"  {COLORS['ok']}✓ Paso {i+1}{COLORS['reset']}")
            passed += 1
        else:
            print(f"  {COLORS['error']}✗ Paso {i+1}: respuesta inesperada{COLORS['reset']}")
            print(f"    Respuesta: {response[:100]}...")
            failed += 1

    total = passed + failed
    color = COLORS["ok"] if failed == 0 else COLORS["error"]
    print(f"\n{color}  {passed}/{total} assertions pasaron{COLORS['reset']}")

    return failed == 0


def _load_agent(industry: str, agent_name: str):
    """Importa dinámicamente el agente solicitado."""
    module_map = {
        ("insurance", "QuoterAgent"): "app.agents.insurance.quoter",
        ("insurance", "ClaimsAgent"): "app.agents.insurance.claims",
        ("insurance", "RenewalsAgent"): "app.agents.insurance.renewals",
        ("insurance", "AcquisitionAgent"): "app.agents.insurance.acquisition",
        ("healthcare", "ReceptionistAgent"): "app.agents.healthcare.receptionist",
        ("healthcare", "ReminderAgent"): "app.agents.healthcare.reminder",
        ("healthcare", "FollowUpAgent"): "app.agents.healthcare.followup",
        ("realestate", "QualifierAgent"): "app.agents.realestate.qualifier",
        ("realestate", "MatcherAgent"): "app.agents.realestate.matcher",
        ("realestate", "VisitSchedulerAgent"): "app.agents.realestate.visit_scheduler",
        ("education", "AdmissionsAgent"): "app.agents.education.admissions",
        ("education", "PaymentsAgent"): "app.agents.education.payments",
        ("education", "AcademicAgent"): "app.agents.education.academic",
    }

    module_path = module_map.get((industry, agent_name))
    if not module_path:
        raise ImportError(f"No se encontró módulo para {industry}/{agent_name}")

    import importlib
    mod = importlib.import_module(module_path)
    return getattr(mod, agent_name)


def _patch_llm(agent_class):
    """Parcha el LLM para retornar respuesta vacía (test sin API key)."""
    original_get_llm = agent_class.get_llm

    def patched_get_llm(self, temperature=None):
        llm = MagicMock()
        async def fake_invoke(messages):
            return MagicMock(content="[LLM deshabilitado en test --no-llm]")
        llm.ainvoke = fake_invoke
        return llm

    agent_class.get_llm = patched_get_llm


# ─── Main ─────────────────────────────────────────────────────────────────────

async def main():
    parser = argparse.ArgumentParser(
        description="Test de conversaciones para agentes de AgentCRM"
    )
    parser.add_argument(
        "--agent",
        default="all",
        choices=list(CONVERSATIONS.keys()) + ["all"],
        help="Agente a testear (default: all)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Mostrar estado Redis en cada paso",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Deshabilitar llamadas reales a OpenAI",
    )
    args = parser.parse_args()

    tests_to_run = (
        list(CONVERSATIONS.keys())
        if args.agent == "all"
        else [args.agent]
    )

    results = {}
    for test_name in tests_to_run:
        ok = await run_test(test_name, verbose=args.verbose, no_llm=args.no_llm)
        results[test_name] = ok
        # Limpiar Redis entre tests
        _mock_redis._store.clear()

    # Resumen
    _print_title("RESUMEN FINAL")
    all_passed = True
    for name, ok in results.items():
        symbol = f"{COLORS['ok']}✓" if ok else f"{COLORS['error']}✗"
        print(f"  {symbol} {name}{COLORS['reset']}")
        if not ok:
            all_passed = False

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    asyncio.run(main())
