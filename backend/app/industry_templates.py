"""
Templates de industria para AgentCRM.
Define pipeline stages, campos customizados, terminología y configuración de agentes
para cada uno de los 4 rubros soportados.
"""
from typing import Any

INDUSTRY_TEMPLATES: dict[str, dict[str, Any]] = {
    "healthcare": {
        "id": "healthcare",
        "name": "Salud",
        "description": "Clínicas, consultorios médicos, centros de salud y hospitales",
        "icon": "🏥",
        "primary_color": "#0EA5E9",
        "demo_available": True,
        "terminology": {
            "contact": "Paciente",
            "contacts": "Pacientes",
            "deal": "Consulta",
            "deals": "Consultas",
            "pipeline": "Flujo de atención",
        },
        "pipeline_stages": [
            "Consulta",
            "Diagnóstico",
            "Tratamiento",
            "Seguimiento",
        ],
        "agents": [
            {
                "name": "HealthcareAgent",
                "description": "Agenda turnos, informa especialidades y hace seguimiento de pacientes",
                "tools": ["schedule_appointment", "search_patient", "update_contact", "create_deal", "send_reminder"],
                "system_prompt": (
                    "Sos el asistente IA de una clínica médica paraguaya. "
                    "Tu objetivo es ayudar a los pacientes a: agendar consultas, obtener información "
                    "sobre especialidades médicas disponibles, recordar sus turnos y hacer seguimiento "
                    "post-consulta. Siempre respondés en español paraguayo, sos amable, empático y "
                    "profesional. Si el paciente describe síntomas de urgencia, derivás inmediatamente "
                    "al médico de guardia. Nunca das diagnósticos médicos."
                ),
            }
        ],
        "custom_fields": [
            {"key": "especialidad", "label": "Especialidad requerida", "type": "select",
             "options": ["Cardiología", "Pediatría", "Traumatología", "Clínica Médica",
                         "Ginecología", "Dermatología", "Neurología", "Oftalmología", "Odontología"],
             "required": False},
            {"key": "obra_social", "label": "Obra social / Seguro", "type": "text", "required": False},
            {"key": "fecha_nacimiento", "label": "Fecha de nacimiento", "type": "date", "required": False},
            {"key": "alergias", "label": "Alergias conocidas", "type": "text", "required": False},
            {"key": "medico_cabecera", "label": "Médico de cabecera", "type": "text", "required": False},
        ],
        "kpi_labels": {
            "total_contacts": "Total pacientes",
            "new_contacts_month": "Pacientes nuevos este mes",
            "active_deals": "Consultas activas",
            "revenue_month": "Facturación del mes",
        },
    },
    "insurance": {
        "id": "insurance",
        "name": "Seguros",
        "description": "Aseguradoras, brokers independientes y agencias de seguros",
        "icon": "🛡️",
        "primary_color": "#10B981",
        "demo_available": True,
        "terminology": {
            "contact": "Asegurado",
            "contacts": "Asegurados",
            "deal": "Póliza",
            "deals": "Pólizas",
            "pipeline": "Ciclo de venta",
        },
        "pipeline_stages": [
            "Prospecto",
            "Cotización",
            "Propuesta",
            "Cierre",
            "Póliza activa",
        ],
        "agents": [
            {
                "name": "InsuranceAgent",
                "description": "Cotiza seguros, explica coberturas y gestiona reclamos",
                "tools": ["calculate_premium", "search_contact", "create_deal", "update_deal_stage", "send_quote"],
                "system_prompt": (
                    "Sos el agente IA de una aseguradora paraguaya. "
                    "Ayudás a cotizar seguros de vida, auto, hogar y salud. "
                    "Calculás primas, explicás coberturas en términos simples y gestionás el proceso "
                    "de apertura de siniestros. Sos profesional, claro con los números y siempre "
                    "transparente sobre las condiciones. Respondés en español y usás el voseo paraguayo."
                ),
            }
        ],
        "custom_fields": [
            {"key": "tipo_seguro", "label": "Tipo de seguro", "type": "select",
             "options": ["Vida", "Auto", "Hogar", "Salud", "Combinado", "Empresarial"],
             "required": True},
            {"key": "vehiculo_marca", "label": "Vehículo (marca/modelo)", "type": "text", "required": False},
            {"key": "vehiculo_anio", "label": "Año del vehículo", "type": "number", "required": False},
            {"key": "poliza_anterior", "label": "¿Tiene póliza anterior?", "type": "boolean", "required": False},
            {"key": "ruc", "label": "RUC (personas jurídicas)", "type": "text", "required": False},
        ],
        "kpi_labels": {
            "total_contacts": "Total asegurados",
            "new_contacts_month": "Prospectos este mes",
            "active_deals": "Pólizas en proceso",
            "revenue_month": "Prima mensual",
        },
    },
    "realestate": {
        "id": "realestate",
        "name": "Inmobiliaria",
        "description": "Inmobiliarias, constructoras, agentes independientes y desarrolladoras",
        "icon": "🏢",
        "primary_color": "#F59E0B",
        "demo_available": True,
        "terminology": {
            "contact": "Cliente",
            "contacts": "Clientes",
            "deal": "Operación",
            "deals": "Operaciones",
            "pipeline": "Embudo de ventas",
        },
        "pipeline_stages": [
            "Interesado",
            "Visita agendada",
            "Propuesta enviada",
            "Negociación",
            "Cierre",
        ],
        "agents": [
            {
                "name": "RealEstateAgent",
                "description": "Busca propiedades, agenda visitas y acompaña el proceso de compra/alquiler",
                "tools": ["search_properties", "schedule_visit", "create_deal", "update_contact", "send_listing"],
                "system_prompt": (
                    "Sos el agente IA de una inmobiliaria paraguaya. "
                    "Ayudás a clientes a encontrar propiedades para compra o alquiler en Paraguay. "
                    "Coordinás visitas, informás sobre barrios de Asunción y Gran Asunción, precios "
                    "del mercado y opciones de financiación. Sos conocedor del mercado local, "
                    "profesional y cercano. Usás el voseo y el español paraguayo en tus respuestas."
                ),
            }
        ],
        "custom_fields": [
            {"key": "tipo_propiedad", "label": "Tipo de propiedad", "type": "select",
             "options": ["Casa", "Apartamento", "Duplex", "Local comercial", "Terreno", "Oficina"],
             "required": False},
            {"key": "operacion", "label": "Operación", "type": "select",
             "options": ["Compra", "Alquiler", "Alquiler con opción a compra"],
             "required": False},
            {"key": "presupuesto_min_usd", "label": "Presupuesto mínimo (USD)", "type": "number", "required": False},
            {"key": "presupuesto_max_usd", "label": "Presupuesto máximo (USD)", "type": "number", "required": False},
            {"key": "zona_preferida", "label": "Zona preferida", "type": "text", "required": False},
            {"key": "dormitorios", "label": "Dormitorios requeridos", "type": "number", "required": False},
        ],
        "kpi_labels": {
            "total_contacts": "Total clientes",
            "new_contacts_month": "Nuevos interesados",
            "active_deals": "Operaciones activas",
            "revenue_month": "Comisiones del mes",
        },
    },
    "education": {
        "id": "education",
        "name": "Educación",
        "description": "Universidades, institutos técnicos, academias y centros educativos",
        "icon": "🎓",
        "primary_color": "#8B5CF6",
        "demo_available": True,
        "terminology": {
            "contact": "Estudiante",
            "contacts": "Estudiantes",
            "deal": "Inscripción",
            "deals": "Inscripciones",
            "pipeline": "Embudo de inscripción",
        },
        "pipeline_stages": [
            "Interesado",
            "Inscripción",
            "Matrícula",
            "Cursando",
            "Egresado",
        ],
        "agents": [
            {
                "name": "EducationAgent",
                "description": "Informa sobre carreras, procesa inscripciones y hace seguimiento de alumnos",
                "tools": ["search_student", "update_enrollment", "create_deal", "send_reminder", "schedule_orientation"],
                "system_prompt": (
                    "Sos el agente IA de un instituto educativo paraguayo. "
                    "Ayudás a prospectos a conocer las carreras disponibles, aranceles, modalidades "
                    "de cursado y el proceso de inscripción. Hacés seguimiento de alumnos activos, "
                    "recordás fechas de pago y evaluaciones. Sos cercano, motivador y usás un lenguaje "
                    "accesible. Respondés en español y usás el voseo paraguayo."
                ),
            }
        ],
        "custom_fields": [
            {"key": "carrera", "label": "Carrera de interés", "type": "select",
             "options": ["Técnico en Sistemas", "Administración de Empresas", "Contabilidad",
                         "Marketing Digital", "Diseño Gráfico", "Ingeniería Industrial",
                         "Derecho", "Medicina", "Psicología", "Arquitectura"],
             "required": False},
            {"key": "modalidad", "label": "Modalidad", "type": "select",
             "options": ["Presencial", "Virtual", "Híbrido"],
             "required": False},
            {"key": "nivel", "label": "Nivel académico", "type": "select",
             "options": ["Técnico", "Licenciatura", "Posgrado", "Maestría"],
             "required": False},
            {"key": "anio_ingreso", "label": "Año de ingreso", "type": "number", "required": False},
            {"key": "beca", "label": "¿Solicitó beca?", "type": "boolean", "required": False},
        ],
        "kpi_labels": {
            "total_contacts": "Total estudiantes",
            "new_contacts_month": "Nuevos interesados",
            "active_deals": "Inscripciones activas",
            "revenue_month": "Aranceles del mes",
        },
    },
}


def get_template(industry: str) -> dict[str, Any]:
    if industry not in INDUSTRY_TEMPLATES:
        raise ValueError(f"Industria '{industry}' no encontrada")
    return INDUSTRY_TEMPLATES[industry]


def get_pipeline_stages(industry: str) -> list[str]:
    return get_template(industry)["pipeline_stages"]


def get_agent_configs(industry: str) -> list[dict[str, Any]]:
    return get_template(industry)["agents"]
