"""
ReceptionistAgent — agendamiento de turnos médicos.

Flujo (state machine):
  step 0: presentación → preguntar especialidad
  step 1: especialidad recibida → preguntar obra social
  step 2: obra social → preguntar fecha/horario preferido
  step 3: fecha/horario → confirmar y crear Deal "Consulta" en etapa "Consulta"
  step 4: confirmación final

Especialidades disponibles: configurable vía industry_templates.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime

from app.agents.base import AgentContext, AgentResponse, BaseAgent

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sos la recepcionista virtual de una clínica médica paraguaya.
Tu objetivo es agendar turnos de forma rápida, amable y eficiente.
Sos empática, no hacés diagnósticos médicos y siempre aclarás que el
médico va a evaluar personalmente al paciente.
Si el paciente describe síntomas graves (dificultad para respirar,
dolor de pecho, pérdida de conciencia), derivás al médico de guardia
o al servicio de emergencias (911).
Usás el voseo paraguayo.
"""

SPECIALTIES = [
    "Clínica Médica", "Pediatría", "Ginecología", "Cardiología",
    "Traumatología", "Dermatología", "Neurología", "Oftalmología", "Odontología",
]

EMERGENCY_SYMPTOMS = [
    "dificultad para respirar", "dolor de pecho", "pecho", "inconsciente",
    "desmayo", "convulsión", "sangrado abundante", "accidente", "infarto",
    "ACV", "parálisis",
]

AVAILABLE_SHIFTS = {
    "mañana": ["08:00", "09:00", "10:00", "11:00"],
    "tarde": ["14:00", "15:00", "16:00", "17:00"],
    "noche": ["18:00", "19:00", "20:00"],
}

ALL_TIMES = [t for times in AVAILABLE_SHIFTS.values() for t in times]


def _detect_specialty(text: str) -> str | None:
    text_lower = text.lower()
    mapping = {
        "clinica": "Clínica Médica", "clínica": "Clínica Médica",
        "general": "Clínica Médica", "médico general": "Clínica Médica",
        "pediatra": "Pediatría", "niño": "Pediatría", "niña": "Pediatría", "bebé": "Pediatría",
        "gineco": "Ginecología", "ginecólogo": "Ginecología",
        "cardio": "Cardiología", "corazón": "Cardiología",
        "traumato": "Traumatología", "hueso": "Traumatología", "fractura": "Traumatología",
        "dermato": "Dermatología", "piel": "Dermatología",
        "neuro": "Neurología", "cabeza": "Neurología",
        "oftalmo": "Oftalmología", "ojo": "Oftalmología", "vista": "Oftalmología",
        "odonto": "Odontología", "diente": "Odontología", "muela": "Odontología",
    }
    for kw, spec in mapping.items():
        if kw in text_lower:
            return spec
    # Buscar especialidad exacta
    for spec in SPECIALTIES:
        if spec.lower() in text_lower:
            return spec
    return None


def _detect_shift(text: str) -> str | None:
    text_lower = text.lower()
    if "mañana" in text_lower or "matutino" in text_lower:
        return "mañana"
    if "tarde" in text_lower or "vespertino" in text_lower:
        return "tarde"
    if "noche" in text_lower or "nocturno" in text_lower:
        return "noche"
    return None


def _extract_date(text: str) -> str | None:
    # Buscar patrones: "15 de mayo", "15/05", "lunes", "mañana", "el lunes"
    today = datetime.utcnow()
    if "mañana" in text.lower():
        from datetime import timedelta
        next_day = today + timedelta(days=1)
        return next_day.strftime("%d/%m/%Y")
    # Patrón dd/mm o dd-mm
    match = re.search(r'\b(\d{1,2})[/\-](\d{1,2})\b', text)
    if match:
        return f"{match.group(1).zfill(2)}/{match.group(2).zfill(2)}/{today.year}"
    # Patrón "15 de mayo"
    months = {
        "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
        "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
        "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
    }
    for month_name, month_num in months.items():
        pattern = rf'\b(\d{{1,2}})\s+de\s+{month_name}\b'
        m = re.search(pattern, text.lower())
        if m:
            return f"{m.group(1).zfill(2)}/{month_num}/{today.year}"
    return None


class ReceptionistAgent(BaseAgent):

    AGENT_NAME = "ReceptionistAgent"

    async def handle(self, ctx: AgentContext) -> AgentResponse:
        state = await self.get_collection_state(ctx) or {"step": 0, "data": {}}
        step = state.get("step", 0)
        data = state.get("data", {})
        msg = ctx.message.strip()

        # Check emergencia en cualquier momento
        msg_lower = msg.lower()
        if any(sym in msg_lower for sym in EMERGENCY_SYMPTOMS):
            return AgentResponse(
                message=(
                    "🚨 *Esto suena como una emergencia médica.*\n\n"
                    "Por favor llamá inmediatamente al *911* o dirigite a la guardia "
                    "de urgencias más cercana.\n\n"
                    "Si podés esperar, describime tus síntomas con más detalle y "
                    "te conecto con el médico de guardia."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 0: Bienvenida ────────────────────────────────────────────────
        if step == 0:
            specialty = _detect_specialty(msg)
            if specialty:
                data["specialty"] = specialty
                state["step"] = 2
            else:
                state["step"] = 1

            state["data"] = data
            await self.set_collection_state(ctx, state)

            if specialty:
                return AgentResponse(
                    message=(
                        f"¡Hola! 😊 Voy a ayudarte a agendar un turno de *{specialty}*.\n\n"
                        "¿Tenés obra social o seguro médico? (Podés nombrar cuál o escribir 'No')"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            specs_list = " • ".join(SPECIALTIES)
            return AgentResponse(
                message=(
                    "¡Hola! 😊 Soy la recepcionista virtual de la clínica.\n\n"
                    f"¿Para qué especialidad necesitás turno?\n\n"
                    f"_{specs_list}_\n\n"
                    "También podés decirme el tipo de consulta que necesitás "
                    "y te oriento."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 1: Recibir especialidad ──────────────────────────────────────
        if step == 1:
            specialty = _detect_specialty(msg)
            if not specialty:
                # Intentar usar el mensaje directamente
                specialty = msg.strip().title() if len(msg) < 30 else None

            if not specialty:
                return AgentResponse(
                    message=(
                        "No pude identificar la especialidad. "
                        "¿Podés escribir el nombre del médico o especialidad que necesitás? "
                        "(ej: Pediatría, Cardiología, Clínica Médica)"
                    ),
                    agent_name=self.AGENT_NAME,
                )

            data["specialty"] = specialty
            state["step"] = 2
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    f"Perfecto, *{specialty}*. ✅\n\n"
                    "¿Tenés obra social o seguro médico? (Nombre o 'No tengo')"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 2: Obra social ───────────────────────────────────────────────
        if step == 2:
            no_insurance = any(w in msg_lower for w in ["no", "ninguna", "no tengo", "particular"])
            data["obra_social"] = None if no_insurance else msg.strip()
            state["step"] = 3
            state["data"] = data
            await self.set_collection_state(ctx, state)

            return AgentResponse(
                message=(
                    "Anotado. ✅\n\n"
                    "¿Qué fecha y turno preferís?\n"
                    "• 🌅 *Mañana* (8:00 - 11:00)\n"
                    "• ☀️ *Tarde* (14:00 - 17:00)\n"
                    "• 🌙 *Noche* (18:00 - 20:00)\n\n"
                    "Por ejemplo: _'lunes por la mañana'_, _'15 de mayo tarde'_, etc."
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 3: Fecha y turno ─────────────────────────────────────────────
        if step == 3:
            shift = _detect_shift(msg)
            date_str = _extract_date(msg)

            if not date_str:
                from datetime import timedelta
                date_str = (datetime.utcnow() + timedelta(days=1)).strftime("%d/%m/%Y")

            if not shift:
                shift = "mañana"

            times = AVAILABLE_SHIFTS.get(shift, ["09:00"])
            selected_time = times[0]

            data["appointment_date"] = date_str
            data["appointment_shift"] = shift
            data["appointment_time"] = selected_time
            state["step"] = 4
            state["data"] = data
            await self.set_collection_state(ctx, state)

            specialty = data.get("specialty", "Consulta")
            obra_social = data.get("obra_social") or "Particular"

            return AgentResponse(
                message=(
                    f"Tengo disponible el siguiente turno:\n\n"
                    f"📋 *Especialidad:* {specialty}\n"
                    f"📅 *Fecha:* {date_str}\n"
                    f"⏰ *Hora:* {selected_time}\n"
                    f"🏥 *Obra social:* {obra_social}\n\n"
                    "¿Confirmamos este turno? (SÍ / NO)"
                ),
                agent_name=self.AGENT_NAME,
            )

        # ── Paso 4: Confirmación ──────────────────────────────────────────────
        if step == 4:
            if any(w in msg_lower for w in ["sí", "si", "yes", "confirmo", "dale", "ok"]):
                # Crear Deal en CRM
                specialty = data.get("specialty", "Consulta")
                contact_name = getattr(ctx.contact, "full_name", "Paciente")

                await self.save_to_crm(
                    ctx,
                    "create_deal",
                    {
                        "title": f"Turno {specialty} — {contact_name}",
                        "stage": "Consulta",
                        "custom_fields": {
                            "especialidad": specialty,
                            "obra_social": data.get("obra_social"),
                            "fecha_turno": data.get("appointment_date"),
                            "hora_turno": data.get("appointment_time"),
                        },
                    },
                    f"Turno agendado: {specialty} — {data.get('appointment_date')} {data.get('appointment_time')}",
                )

                # Actualizar contacto con obra social si la tiene
                if data.get("obra_social") and ctx.db:
                    try:
                        from app.services.contact_service import update_contact
                        from app.schemas.contact import ContactUpdate
                        cf = dict(getattr(ctx.contact, "custom_fields", {}) or {})
                        cf["obra_social"] = data["obra_social"]
                        await update_contact(ctx.db, ctx.contact, ContactUpdate(custom_fields=cf))
                        await ctx.db.flush()
                    except Exception as e:
                        logger.warning("No se pudo actualizar obra social: %s", e)

                await self.clear_collection_state(ctx)

                return AgentResponse(
                    message=(
                        f"✅ *¡Turno confirmado!*\n\n"
                        f"📋 {specialty}\n"
                        f"📅 {data.get('appointment_date')} a las {data.get('appointment_time')}\n\n"
                        f"🔔 Te vamos a enviar un recordatorio *24 horas antes* del turno.\n\n"
                        f"*Recordá traer:*\n"
                        f"• Documento de identidad\n"
                        f"• Carnet de obra social (si tenés)\n"
                        f"• Resultados de estudios previos (si tenés)\n\n"
                        f"¡Hasta pronto! 😊"
                    ),
                    action="deal_created",
                    agent_name=self.AGENT_NAME,
                )

            # Rechaza → limpiar estado
            await self.clear_collection_state(ctx)
            return AgentResponse(
                message=(
                    "Entendido, cancelé la reserva. "
                    "Cuando quieras agendar, escribime y buscamos el turno que mejor te quede. 😊"
                ),
                agent_name=self.AGENT_NAME,
            )

        return AgentResponse(
            message="¿Para qué especialidad necesitás el turno?",
            agent_name=self.AGENT_NAME,
        )

    def get_tools(self) -> list:
        return []
