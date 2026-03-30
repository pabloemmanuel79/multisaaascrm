"""
Demo Simulator — simula conversaciones completas para el pitch de inversión.

Uso:
    python -m app.agents.demo_simulator                     # menú interactivo
    python -m app.agents.demo_simulator --industry insurance
    python -m app.agents.demo_simulator --industry healthcare --fast
    python -m app.agents.demo_simulator --list

El simulador muestra:
  - Mensajes del cliente apareciendo letra a letra (typing effect)
  - Qué agente está procesando
  - La respuesta del AI en tiempo real
  - Los datos que se guardarían en el CRM
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

# ─── ANSI Colors ─────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"

# Paleta por rol
C_CLIENT   = "\033[38;5;39m"    # azul cielo  — mensajes del cliente
C_AGENT    = "\033[38;5;82m"    # verde        — respuesta del agente
C_SYSTEM   = "\033[38;5;220m"   # amarillo     — info del sistema / routing
C_CRM      = "\033[38;5;213m"   # magenta      — datos guardados en CRM
C_TITLE    = "\033[38;5;255m"   # blanco       — títulos
C_BORDER   = "\033[38;5;240m"   # gris         — decoración
C_SUCCESS  = "\033[38;5;46m"    # verde brillante
C_ERROR    = "\033[38;5;196m"   # rojo


# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class SimMessage:
    role: str          # "client" | "agent"
    text: str
    agent_name: str = ""
    crm_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class DemoScenario:
    industry: str
    title: str
    description: str
    contact_name: str
    contact_phone: str
    messages: list[SimMessage]


# ─── Scenarios ────────────────────────────────────────────────────────────────

SCENARIOS: dict[str, DemoScenario] = {
    "insurance": DemoScenario(
        industry="insurance",
        title="Seguro de Auto — Cotización + Siniestro",
        description="Carlos consulta precio de seguro, luego reporta un choque",
        contact_name="Carlos Villalba",
        contact_phone="+595981234567",
        messages=[
            SimMessage(
                role="client",
                text="Buenas tardes! quiero cotizar un seguro para mi auto, un Toyota Corolla 2022",
                crm_data={"evento": "primer_contacto", "canal": "whatsapp", "fuente": "organica"},
            ),
            SimMessage(
                role="agent",
                text="¡Buenas tardes Carlos! 👋 Claro, te ayudo con la cotización del Toyota Corolla 2022.\n¿El auto es 0km o ya tiene algunos km? Y, ¿buscás cobertura básica (terceros) o todo riesgo?",
                agent_name="QuoterAgent",
                crm_data={
                    "contacto_creado": "Carlos Villalba",
                    "telefono": "+595981234567",
                    "estado": "lead_caliente",
                    "score": 35,
                },
            ),
            SimMessage(
                role="client",
                text="tiene 15000 km, busco todo riesgo con franquicia baja",
            ),
            SimMessage(
                role="agent",
                text="Perfecto! Para el Corolla 2022 con todo riesgo tenés estas opciones:\n\n🥇 *Premium* — ₲ 890.000/mes — franquicia ₲ 500.000\n🥈 *Plus* — ₲ 720.000/mes — franquicia ₲ 1.200.000\n\n¿Cuál te interesa más, che?",
                agent_name="QuoterAgent",
                crm_data={
                    "deal_creado": "Cotización Corolla 2022",
                    "etapa": "cotizacion_enviada",
                    "valor_estimado": 890000,
                    "moneda": "PYG",
                    "probabilidad": 45,
                },
            ),
            SimMessage(
                role="client",
                text="la premium me interesa. Una consulta, tuve un accidente ayer, choqué contra un poste. Igual no tengo seguro todavía",
            ),
            SimMessage(
                role="agent",
                text="Entiendo, Carlos. Lamentablemente sin póliza activa no podemos cubrir ese siniestro. 😔\n\nPero podemos activar el seguro HOY mismo — si contratás antes de las 18hs, queda vigente desde mañana.\n¿Te mando el link de contratación?",
                agent_name="ClaimsAgent",
                crm_data={
                    "siniestro_registrado": "Choque contra poste",
                    "fecha": datetime.now().strftime("%Y-%m-%d"),
                    "estado_siniestro": "sin_cobertura_pendiente_contratacion",
                    "deal_etapa_actualizada": "cierre_urgente",
                    "score_actualizado": 85,
                },
            ),
            SimMessage(
                role="client",
                text="sí! mandame el link, quiero contratar hoy",
            ),
            SimMessage(
                role="agent",
                text="¡Genial! 🎉 Te mando el link ahora:\nhttps://agentcrm.com/contratar/premium-corolla\n\nEl proceso tarda 5 minutos. Cualquier duda estoy acá. ¡Suerte con el trámite del choque, Carlos!",
                agent_name="QuoterAgent",
                crm_data={
                    "deal_etapa_actualizada": "link_enviado",
                    "tarea_creada": "Seguimiento 24hs — verificar contratación",
                    "notificacion_agente": "Lead caliente — Carlos listo para contratar",
                },
            ),
        ],
    ),

    "healthcare": DemoScenario(
        industry="healthcare",
        title="Clínica — Turno + Recordatorio",
        description="María agenda un turno con cardiología y confirma al día siguiente",
        contact_name="María González de Peña",
        contact_phone="+595991876543",
        messages=[
            SimMessage(
                role="client",
                text="Hola buen día, necesito un turno con cardiología para mi esposo",
                crm_data={"evento": "primer_contacto", "canal": "whatsapp"},
            ),
            SimMessage(
                role="agent",
                text="¡Buen día! 😊 Con gusto le ayudo.\n¿El turno es para usted o para otra persona? Y, ¿tiene alguna preferencia de día o turno mañana/tarde?",
                agent_name="ReceptionistAgent",
                crm_data={
                    "contacto_creado": "María González de Peña",
                    "telefono": "+595991876543",
                    "estado": "nuevo",
                },
            ),
            SimMessage(
                role="client",
                text="Es para mi esposo, Juan Carlos Peña, tiene 58 años. Preferimos el jueves a la tarde si hay",
            ),
            SimMessage(
                role="agent",
                text="Perfecto María. Tengo disponibilidad con el *Dr. Rodríguez* (Cardiólogo) el:\n\n📅 *Jueves 3 de abril* — 15:30 hs\n📅 *Jueves 3 de abril* — 17:00 hs\n\n¿Cuál prefieren?",
                agent_name="ReceptionistAgent",
                crm_data={
                    "paciente_registrado": "Juan Carlos Peña, 58 años",
                    "especialidad_solicitada": "Cardiología",
                    "medico_asignado": "Dr. Rodríguez",
                },
            ),
            SimMessage(
                role="client",
                text="el de las 15:30 perfecto",
            ),
            SimMessage(
                role="agent",
                text="✅ ¡Turno confirmado!\n\n*Juan Carlos Peña*\nDr. Rodríguez — Cardiología\nJueves 3 de abril — 15:30 hs\nConsultorio 4, piso 2\n\nLe enviaré un recordatorio el miércoles. ¿Necesita algo más?",
                agent_name="ReceptionistAgent",
                crm_data={
                    "turno_agendado": "Jueves 3 abril 15:30",
                    "deal_creado": "Consulta Cardiología — Juan Peña",
                    "tarea_recordatorio": "Recordatorio automático miércoles 2 abril 10:00",
                    "score_contacto": 60,
                },
            ),
            SimMessage(
                role="client",
                text="No, muchas gracias! Muy amable",
            ),
            SimMessage(
                role="agent",
                text="¡A usted! Que tenga buen día 🙏 Cualquier consulta estamos disponibles las 24 hs por este medio.",
                agent_name="ReceptionistAgent",
                crm_data={
                    "conversacion_estado": "resuelta_por_ia",
                    "satisfaccion_estimada": "positiva",
                    "timeline_actualizado": "Turno agendado exitosamente",
                },
            ),
        ],
    ),

    "realestate": DemoScenario(
        industry="realestate",
        title="Inmobiliaria — Calificación + Visita",
        description="Diego busca departamento para alquilar, agenda visita",
        contact_name="Diego Martínez",
        contact_phone="+595972345678",
        messages=[
            SimMessage(
                role="client",
                text="Hola! Vi su anuncio en Instagram, busco depa en alquiler en Asunción",
                crm_data={"evento": "primer_contacto", "fuente": "instagram_ads"},
            ),
            SimMessage(
                role="agent",
                text="¡Hola Diego! Bienvenido 👏 Te ayudo a encontrar el departamento ideal.\n\n¿Cuántas habitaciones necesitás? ¿Y tenés pensado un presupuesto aproximado en mente?",
                agent_name="QualifierAgent",
                crm_data={
                    "contacto_creado": "Diego Martínez",
                    "fuente": "instagram_ads",
                    "estado": "nuevo_lead",
                    "score": 25,
                },
            ),
            SimMessage(
                role="client",
                text="2 habitaciones, presupuesto hasta 2 millones de guaraníes. Zona Villa Morra o Carmelitas si puede ser",
            ),
            SimMessage(
                role="agent",
                text="¡Perfecto! Tenés buen criterio, son zonas muy lindas 🏙️\n\nDejaме buscar opciones que encajen. ¿Necesitás estacionamiento? ¿Y para cuándo estarías mirando mudarte?",
                agent_name="QualifierAgent",
                crm_data={
                    "presupuesto_registrado": "2.000.000 PYG",
                    "zona_preferida": "Villa Morra / Carmelitas",
                    "habitaciones": 2,
                    "score_actualizado": 55,
                },
            ),
            SimMessage(
                role="client",
                text="sí necesito estacionamiento, para el 1 de mayo si tenemos suerte",
            ),
            SimMessage(
                role="agent",
                text="Tengo 3 opciones que te van a interesar:\n\n🏢 *Av. Mcal. López 1250* — 2 dorm, cochera — ₲ 1.850.000/mes\n🏢 *Carmelitas 850* — 2 dorm, cochera, piscina — ₲ 1.980.000/mes\n🏢 *Villa Morra Center* — 2 dorm, cochera, gimnasio — ₲ 2.000.000/mes\n\n¿Cuál o cuáles te gustaría visitar?",
                agent_name="MatcherAgent",
                crm_data={
                    "propiedades_mostradas": 3,
                    "match_score_promedio": 87,
                    "deal_creado": "Búsqueda alquiler 2D Diego Martínez",
                    "etapa": "opciones_presentadas",
                },
            ),
            SimMessage(
                role="client",
                text="me interesa el de Carmelitas y el de Villa Morra, ¿puedo visitarlos este fin de semana?",
            ),
            SimMessage(
                role="agent",
                text="¡Claro! Tenemos disponibilidad:\n\n📍 *Carmelitas 850* — Sábado 29/3 a las 10:00 hs\n📍 *Villa Morra Center* — Sábado 29/3 a las 11:30 hs\n\nAsí los ves los dos en la misma mañana. ¿Te viene bien?",
                agent_name="VisitSchedulerAgent",
                crm_data={
                    "visitas_agendadas": 2,
                    "fecha_visitas": "Sábado 29 marzo",
                    "tarea_creada": "Preparar documentación para visitas",
                    "deal_etapa": "visita_agendada",
                    "probabilidad": 70,
                    "score_actualizado": 80,
                },
            ),
            SimMessage(
                role="client",
                text="perfecto! muchas gracias, ya quedo así",
            ),
            SimMessage(
                role="agent",
                text="¡Genial Diego! 🎉 Te confirmo:\n\n✅ Carmelitas 850 — Sáb 29/3, 10:00 hs\n✅ Villa Morra Center — Sáb 29/3, 11:30 hs\n\nTe mando la ubicación exacta el viernes. ¡Nos vemos el sábado!",
                agent_name="VisitSchedulerAgent",
                crm_data={
                    "recordatorio_programado": "Viernes 28/3 — enviar ubicaciones",
                    "conversacion_estado": "resuelta_por_ia",
                    "timeline": "2 visitas confirmadas para el sábado",
                },
            ),
        ],
    ),

    "education": DemoScenario(
        industry="education",
        title="Universidad — Admisiones + Inscripción",
        description="Valentina consulta sobre Ingeniería Informática y se inscribe",
        contact_name="Valentina Duarte",
        contact_phone="+595984567890",
        messages=[
            SimMessage(
                role="client",
                text="Hola buen día! Quiero información sobre la carrera de Ingeniería Informática",
                crm_data={"evento": "primer_contacto", "canal": "whatsapp", "fuente": "web"},
            ),
            SimMessage(
                role="agent",
                text="¡Hola Valentina! ¡Bienvenida! 🎓 ¡Excelente elección!\n\nIngeniería Informática tiene una duración de 5 años. ¿Sos bachiller reciente o hace tiempo terminaste el secundario?",
                agent_name="AdmissionsAgent",
                crm_data={
                    "contacto_creado": "Valentina Duarte",
                    "interes": "Ingeniería Informática",
                    "estado": "prospecto",
                    "score": 30,
                },
            ),
            SimMessage(
                role="client",
                text="terminé el año pasado, busco empezar en el segundo semestre de este año",
            ),
            SimMessage(
                role="agent",
                text="¡Perfecto! El segundo semestre empieza el *28 de julio*. Todavía estás a tiempo 🙌\n\nLa cuota mensual es de *₲ 850.000* y hay becas del 30% para egresados del 2024. ¿Te interesa aplicar a la beca?",
                agent_name="AdmissionsAgent",
                crm_data={
                    "semestre_interes": "2do semestre 2026",
                    "elegible_beca": True,
                    "cuota_base": 850000,
                    "score_actualizado": 60,
                },
            ),
            SimMessage(
                role="client",
                text="sí me interesa la beca! ¿Qué documentos necesito para inscribirme?",
            ),
            SimMessage(
                role="agent",
                text="Para inscripción y solicitud de beca necesitás:\n\n📄 Cédula de identidad (frente y dorso)\n📄 Certificado de bachillerato original\n📄 2 fotos carnet\n📄 Comprobante de domicilio\n\nPodés traerlos al Campus o enviarnos fotos por aquí. ¿Cómo preferís?",
                agent_name="AdmissionsAgent",
                crm_data={
                    "etapa_deal": "documentacion_solicitada",
                    "deal_creado": "Inscripción Ing. Informática — Valentina Duarte",
                    "valor_deal": 850000,
                    "probabilidad": 75,
                },
            ),
            SimMessage(
                role="client",
                text="prefiero enviarlos por acá, es más cómodo. Los mando hoy a la tarde",
            ),
            SimMessage(
                role="agent",
                text="¡Perfecto! Cuando los mandes los revisamos y en 24hs te confirmamos el estado de la beca 📲\n\nMientras tanto, ¿querés que te cuente cómo son las primeras materias del primer año?",
                agent_name="AdmissionsAgent",
                crm_data={
                    "tarea_creada": "Revisar documentación Valentina — hoy tarde",
                    "notificacion_admisiones": "Prospecto enviando docs hoy — alta probabilidad cierre",
                    "score_final": 90,
                    "etapa_deal": "documentacion_en_camino",
                },
            ),
        ],
    ),
}


# ─── Renderer ─────────────────────────────────────────────────────────────────

class DemoRenderer:
    """Maneja todo el output visual del simulador."""

    def __init__(self, fast: bool = False):
        self.fast = fast
        self.char_delay   = 0.008 if not fast else 0.0
        self.msg_delay    = 1.4   if not fast else 0.0
        self.typing_delay = 0.8   if not fast else 0.0

    def clear(self):
        print("\033[2J\033[H", end="", flush=True)

    def header(self, scenario: DemoScenario):
        width = 64
        border = C_BORDER + "─" * width + RESET
        print()
        print(border)
        print(f"{C_TITLE}{BOLD}  AgentCRM — Demo en Vivo{RESET}")
        print(f"{C_BORDER}  Industria: {C_SYSTEM}{scenario.industry.upper()}{RESET}")
        print(f"{C_BORDER}  Escenario: {C_TITLE}{scenario.title}{RESET}")
        print(f"{C_BORDER}  {scenario.description}{RESET}")
        print(border)
        print(f"  {C_BORDER}Contacto:{RESET} {C_CLIENT}{scenario.contact_name}{RESET}  "
              f"{C_BORDER}Tel:{RESET} {DIM}{scenario.contact_phone}{RESET}")
        print(border)
        print()

    def _print_typing(self, name: str, is_client: bool):
        color = C_CLIENT if is_client else C_AGENT
        label = f"  {color}{name}{RESET} {DIM}está escribiendo...{RESET}"
        print(label, end="\r", flush=True)
        time.sleep(self.typing_delay)
        # Limpiar la línea
        print(" " * len(label), end="\r", flush=True)

    def _typewrite(self, text: str, color: str, prefix: str = ""):
        """Imprime texto con efecto de tipeo."""
        print(prefix, end="", flush=True)
        for char in text:
            print(f"{color}{char}{RESET}", end="", flush=True)
            if self.char_delay > 0:
                time.sleep(self.char_delay)
        print()

    def client_message(self, contact_name: str, text: str, crm_data: dict):
        self._print_typing(contact_name, is_client=True)

        # Bubble cliente (derecha)
        ts = datetime.now().strftime("%H:%M")
        lines = text.split("\n")
        print(f"\n  {C_CLIENT}{BOLD}👤 {contact_name}{RESET}  {DIM}{ts}{RESET}")
        for line in lines:
            self._typewrite(f"  {line}", C_CLIENT, prefix="")
        print()

        if crm_data:
            self._print_crm(crm_data, label="  📥 CRM ← datos capturados")

        time.sleep(self.msg_delay * 0.5)

    def agent_message(self, agent_name: str, text: str, crm_data: dict):
        self._print_typing("AgentCRM AI", is_client=False)

        # Routing indicator
        print(f"  {C_SYSTEM}⚡ Enrutado a: {BOLD}{agent_name}{RESET}")
        time.sleep(0.3 if not self.fast else 0)

        ts = datetime.now().strftime("%H:%M")
        lines = text.split("\n")
        print(f"\n  {C_AGENT}{BOLD}🤖 AgentCRM{RESET}  {DIM}{ts}{RESET}")
        for line in lines:
            self._typewrite(f"  {line}", C_AGENT, prefix="")
        print()

        if crm_data:
            self._print_crm(crm_data, label="  💾 CRM → datos actualizados")

        time.sleep(self.msg_delay)

    def _print_crm(self, data: dict, label: str):
        print(f"{C_CRM}{DIM}{label}:{RESET}")
        for k, v in data.items():
            print(f"    {DIM}{C_BORDER}•{RESET} {C_CRM}{k}{RESET}{DIM}: {v}{RESET}")
        print()

    def separator(self):
        print(f"  {C_BORDER}{'·' * 58}{RESET}")
        print()

    def summary(self, scenario: DemoScenario, elapsed: float):
        width = 64
        border = C_BORDER + "─" * width + RESET
        print(border)
        print(f"{C_SUCCESS}{BOLD}  ✅ DEMO COMPLETADO{RESET}")
        print(f"  {C_BORDER}Tiempo total:{RESET} {elapsed:.1f}s")
        print(f"  {C_BORDER}Mensajes:{RESET} {len(scenario.messages)}")

        # Contar datos de CRM guardados
        all_crm = {}
        for m in scenario.messages:
            all_crm.update(m.crm_data)
        print(f"  {C_BORDER}Campos CRM capturados:{RESET} {len(all_crm)}")

        agents_used = {m.agent_name for m in scenario.messages if m.agent_name}
        print(f"  {C_BORDER}Agentes activados:{RESET} {', '.join(agents_used)}")
        print(border)
        print()


# ─── Simulator ────────────────────────────────────────────────────────────────

class DemoSimulator:
    """Ejecuta el demo scenario mostrando la conversación en vivo."""

    def __init__(self, fast: bool = False):
        self.renderer = DemoRenderer(fast=fast)

    def run(self, scenario: DemoScenario):
        self.renderer.clear()
        self.renderer.header(scenario)

        input(f"  {DIM}Presioná ENTER para comenzar la demo...{RESET}\n")

        start = time.time()

        for i, msg in enumerate(scenario.messages):
            if i > 0:
                self.renderer.separator()

            if msg.role == "client":
                self.renderer.client_message(
                    scenario.contact_name,
                    msg.text,
                    msg.crm_data,
                )
            else:
                self.renderer.agent_message(
                    msg.agent_name,
                    msg.text,
                    msg.crm_data,
                )

        elapsed = time.time() - start
        self.renderer.summary(scenario, elapsed)

    def run_all(self, fast: bool = False):
        """Ejecuta todos los escenarios en secuencia."""
        industries = list(SCENARIOS.keys())
        for i, ind in enumerate(industries, 1):
            scenario = SCENARIOS[ind]
            print(f"\n{C_SYSTEM}{BOLD}  [{i}/{len(industries)}] {scenario.title}{RESET}")
            time.sleep(0.5 if not fast else 0)
            self.run(scenario)
            if i < len(industries):
                input(f"  {DIM}Presioná ENTER para el siguiente escenario...{RESET}\n")


# ─── Interactive menu ─────────────────────────────────────────────────────────

def interactive_menu(fast: bool):
    sim = DemoSimulator(fast=fast)

    while True:
        print(f"\n{C_TITLE}{BOLD}  AgentCRM — Simulador de Demo{RESET}")
        print(f"  {C_BORDER}{'─' * 40}{RESET}")

        options = list(SCENARIOS.items())
        for i, (key, sc) in enumerate(options, 1):
            print(f"  {C_SYSTEM}{i}.{RESET} [{key.upper()}] {sc.title}")
        print(f"  {C_SYSTEM}{len(options)+1}.{RESET} Todos los escenarios")
        print(f"  {C_SYSTEM}0.{RESET} Salir")
        print()

        choice = input(f"  Elegí una opción: ").strip()

        if choice == "0":
            print(f"\n  {DIM}¡Hasta luego!{RESET}\n")
            break
        elif choice == str(len(options) + 1):
            sim.run_all(fast=fast)
        elif choice.isdigit() and 1 <= int(choice) <= len(options):
            _, scenario = options[int(choice) - 1]
            sim.run(scenario)
        else:
            print(f"  {C_ERROR}Opción inválida.{RESET}")


# ─── CLI entry point ──────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="AgentCRM Demo Simulator — para presentaciones de inversión",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python -m app.agents.demo_simulator
  python -m app.agents.demo_simulator --industry insurance
  python -m app.agents.demo_simulator --industry healthcare --fast
  python -m app.agents.demo_simulator --all --fast
  python -m app.agents.demo_simulator --list
        """,
    )
    parser.add_argument(
        "--industry",
        choices=list(SCENARIOS.keys()),
        help="Industria a simular",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Ejecutar todos los escenarios",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Sin delays — ideal para capturas de pantalla",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Listar escenarios disponibles",
    )

    args = parser.parse_args()

    if args.list:
        print(f"\n{C_TITLE}{BOLD}  Escenarios disponibles:{RESET}\n")
        for key, sc in SCENARIOS.items():
            print(f"  {C_SYSTEM}{key:<12}{RESET} {sc.title}")
            print(f"  {' '*12} {DIM}{sc.description}{RESET}\n")
        return

    sim = DemoSimulator(fast=args.fast)

    if args.all:
        sim.run_all(fast=args.fast)
    elif args.industry:
        sim.run(SCENARIOS[args.industry])
    else:
        interactive_menu(fast=args.fast)


if __name__ == "__main__":
    main()
