"""
Servicio de seed de datos demo.
Genera 50 contactos con deals y conversaciones por industria.
Datos realistas: nombres, cédulas y ciudades paraguayas.
"""
import random
import uuid
from datetime import datetime, timedelta, date

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.security import hash_password
from app.models import (
    AgentConfig,
    Contact,
    Conversation,
    ConversationStatus,
    ContactStatus,
    Currency,
    Deal,
    DealStatus,
    Event,
    EventType,
    EntityType,
    Industry,
    LeadSource,
    Message,
    MessageRole,
    MessageType,
    Notification,
    NotificationType,
    Plan,
    Role,
    Tenant,
    Timeline,
    User,
)

# ─── Datos base paraguayos ────────────────────────────────────────────────────

NOMBRES_MASCULINOS = [
    "Carlos", "Juan", "Miguel", "Diego", "Pedro", "Fernando", "Rodrigo",
    "Andrés", "Luis", "Gustavo", "Roberto", "Alejandro", "Daniel", "Pablo",
    "Jorge", "Ricardo", "Héctor", "Sebastián", "Martín", "Oscar",
    "Ramón", "Víctor", "Eduardo", "Ignacio", "Fabián", "Nelson", "Walter",
    "Mario", "Hugo", "Raúl",
]

NOMBRES_FEMENINOS = [
    "María", "Ana", "Laura", "Sofía", "Valentina", "Gabriela", "Patricia",
    "Carmen", "Rosa", "Lucía", "Claudia", "Marcela", "Sandra", "Verónica",
    "Andrea", "Natalia", "Paola", "Carolina", "Lorena", "Diana",
    "Miriam", "Elena", "Beatriz", "Graciela", "Marta", "Judith", "Celia",
    "Inés", "Viviana", "Mónica",
]

APELLIDOS = [
    "González", "Rodríguez", "Martínez", "García", "López", "Benítez",
    "Ramírez", "Torres", "Flores", "Ramos", "Jiménez", "Díaz", "Sánchez",
    "Rojas", "Morales", "Pérez", "Cruz", "Cabrera", "Ortega", "Medina",
    "Acosta", "Cardozo", "Villalba", "Riveros", "Insfrán", "Bogado",
    "Báez", "Aquino", "Gaona", "Duarte", "Ayala", "Brítez", "Cáceres",
    "Paredes", "Núñez", "Ozuna", "Vallejos", "Colmán", "Gómez", "Paniagua",
]

CIUDADES_PY = [
    "Asunción", "San Lorenzo", "Luque", "Capiatá", "Lambaré",
    "Fernando de la Mora", "Limpio", "Ñemby", "Villa Elisa",
    "Mariano Roque Alonso", "Encarnación", "Ciudad del Este",
    "Pedro Juan Caballero", "Coronel Oviedo", "Caaguazú",
    "Villarrica", "Concepción", "Hernandarias", "Itauguá", "Ypacaraí",
    "Areguá", "San Antonio", "Ypané", "Guarambaré", "Tobatí",
]

LEAD_SOURCES = list(LeadSource)

# Prefijos de teléfono WhatsApp paraguayos (09XX)
PREFIJOS_PY = ["0981", "0982", "0983", "0984", "0985", "0986", "0991", "0992", "0993", "0994", "0971", "0972", "0973", "0961", "0962"]


def _random_phone() -> str:
    prefijo = random.choice(PREFIJOS_PY)
    numero = random.randint(100000, 999999)
    return f"+595{prefijo[1:]}{numero}"


def _random_cedula() -> str:
    return f"{random.randint(1, 9)}.{random.randint(100, 999)}.{random.randint(100, 999)}"


def _random_name() -> tuple[str, str]:
    """Retorna (full_name, genero)"""
    if random.random() < 0.5:
        nombre = random.choice(NOMBRES_MASCULINOS)
        genero = "M"
    else:
        nombre = random.choice(NOMBRES_FEMENINOS)
        genero = "F"
    apellido1 = random.choice(APELLIDOS)
    apellido2 = random.choice(APELLIDOS)
    return f"{nombre} {apellido1} {apellido2}", genero


def _random_email(full_name: str) -> str | None:
    if random.random() < 0.6:  # 60% tienen email
        clean = full_name.lower().split()[0]
        domain = random.choice(["gmail.com", "hotmail.com", "yahoo.com", "outlook.com"])
        num = random.randint(1, 99)
        return f"{clean}{num}@{domain}"
    return None


def _days_ago(days: int) -> datetime:
    return datetime.utcnow() - timedelta(days=days)


def _random_date_ago(max_days: int = 180) -> datetime:
    return datetime.utcnow() - timedelta(days=random.randint(0, max_days))


# ─── Configuraciones por industria ───────────────────────────────────────────

INDUSTRY_CONFIGS = {
    Industry.healthcare: {
        "tenant_name": "Clínica Santa Rosa",
        "tenant_slug": "clinica-santa-rosa",
        "admin_email": "admin@clinicasantarosa.com",
        "primary_color": "#0EA5E9",
        "pipeline_stages": ["Consulta", "Diagnóstico", "Tratamiento", "Seguimiento"],
        "agent_name": "HealthcareAgent",
        "system_prompt": (
            "Sos el asistente IA de una clínica médica paraguaya. "
            "Ayudás a los pacientes a agendar consultas, obtener información sobre especialidades, "
            "recordar turnos y hacer seguimiento post-consulta. "
            "Siempre respondés en español paraguayo, sos amable y empático. "
            "Si hay urgencia médica, derivás inmediatamente al médico de guardia."
        ),
        "tools": ["schedule_appointment", "search_patient", "update_contact", "create_deal"],
        "custom_fields_contacts": lambda: {
            "especialidad": random.choice(["Cardiología", "Pediatría", "Traumatología", "Clínica Médica", "Ginecología", "Dermatología"]),
            "obra_social": random.choice(["IPS", "Particular", "ANDE", "Policía Nacional", None]),
            "ultima_consulta": (_random_date_ago(365)).strftime("%Y-%m-%d"),
        },
        "deal_title": lambda contact_name, stage: f"Consulta {stage} - {contact_name}",
        "deal_values": [150000, 200000, 350000, 500000, 800000, 1200000],
        "deal_currency": Currency.PYG,
    },
    Industry.insurance: {
        "tenant_name": "Seguros Guaraní",
        "tenant_slug": "seguros-guarani",
        "admin_email": "admin@segurosguarani.com",
        "primary_color": "#10B981",
        "pipeline_stages": ["Prospecto", "Cotización", "Propuesta", "Cierre", "Póliza"],
        "agent_name": "InsuranceAgent",
        "system_prompt": (
            "Sos el agente IA de una aseguradora paraguaya. "
            "Ayudás a cotizar seguros de vida, auto, hogar y salud. "
            "Calculás primas, explicás coberturas y gestionás siniestros. "
            "Respondés en español, sos profesional y claro con los números."
        ),
        "tools": ["calculate_premium", "search_contact", "create_deal", "update_deal_stage"],
        "custom_fields_contacts": lambda: {
            "tipo_seguro": random.choice(["Vida", "Auto", "Hogar", "Salud", "Combinado"]),
            "vehiculo": random.choice(["Toyota Hilux", "Nissan Frontier", "Honda Civic", "Chevrolet S10", None]),
            "poliza_anterior": random.choice([True, False]),
        },
        "deal_title": lambda contact_name, stage: f"Seguro {random.choice(['Vida','Auto','Hogar'])} - {contact_name}",
        "deal_values": [500000, 1000000, 1500000, 2000000, 3500000, 5000000],
        "deal_currency": Currency.PYG,
    },
    Industry.realestate: {
        "tenant_name": "Inmobiliaria Ñandutí",
        "tenant_slug": "inmobiliaria-nanduti",
        "admin_email": "admin@nanduti.com",
        "primary_color": "#F59E0B",
        "pipeline_stages": ["Interesado", "Visita", "Propuesta", "Negociación", "Cierre"],
        "agent_name": "RealEstateAgent",
        "system_prompt": (
            "Sos el agente IA de una inmobiliaria paraguaya. "
            "Ayudás a clientes a encontrar propiedades para compra o alquiler. "
            "Coordinás visitas, informás sobre barrios, precios y financiación. "
            "Conocés el mercado inmobiliario de Asunción y Gran Asunción."
        ),
        "tools": ["search_properties", "schedule_visit", "create_deal", "update_contact"],
        "custom_fields_contacts": lambda: {
            "tipo_propiedad": random.choice(["Casa", "Apartamento", "Local Comercial", "Terreno", "Duplex"]),
            "presupuesto_usd": random.choice([50000, 80000, 120000, 180000, 250000, 400000]),
            "operacion": random.choice(["Compra", "Alquiler"]),
            "zona_preferida": random.choice(["Asunción", "San Lorenzo", "Lambaré", "Luque", "Fernando de la Mora"]),
        },
        "deal_title": lambda contact_name, stage: f"{random.choice(['Casa','Apto','Local'])} - {contact_name}",
        "deal_values": [50000, 80000, 120000, 180000, 250000, 400000],
        "deal_currency": Currency.USD,
    },
    Industry.education: {
        "tenant_name": "Academia Progreso",
        "tenant_slug": "academia-progreso",
        "admin_email": "admin@academiaprogreso.com",
        "primary_color": "#8B5CF6",
        "pipeline_stages": ["Interesado", "Inscripción", "Matrícula", "Cursando", "Egresado"],
        "agent_name": "EducationAgent",
        "system_prompt": (
            "Sos el agente IA de un instituto educativo paraguayo. "
            "Ayudás a prospectos a conocer carreras, aranceles, modalidades y proceso de inscripción. "
            "Hacés seguimiento de alumnos, recordás fechas de pago y exámenes. "
            "Respondés en español, sos cercano y motivador."
        ),
        "tools": ["search_student", "update_enrollment", "create_deal", "send_reminder"],
        "custom_fields_contacts": lambda: {
            "carrera": random.choice([
                "Técnico en Sistemas", "Administración de Empresas",
                "Contabilidad", "Marketing Digital", "Diseño Gráfico",
                "Ingeniería Industrial", "Derecho",
            ]),
            "modalidad": random.choice(["Presencial", "Virtual", "Híbrido"]),
            "nivel": random.choice(["Técnico", "Licenciatura", "Posgrado"]),
            "generacion": random.choice(["2024", "2025", "2026"]),
        },
        "deal_title": lambda contact_name, stage: f"Inscripción {random.choice(['Sistemas','Administración','Marketing'])} - {contact_name}",
        "deal_values": [2000000, 3500000, 5000000, 7500000, 10000000],
        "deal_currency": Currency.PYG,
    },
}

# Mensajes demo por industria
DEMO_MESSAGES = {
    Industry.healthcare: [
        ("user", "Hola, necesito sacar un turno con cardiología"),
        ("assistant", "¡Hola! Con gusto te ayudo. ¿Para qué fecha preferís el turno? Tenemos disponibilidad lunes a viernes de 8 a 17hs."),
        ("user", "Para el próximo martes si es posible"),
        ("assistant", "Perfecto. El martes tenemos disponibilidad a las 9:00, 10:30 y 14:00. ¿Cuál te queda mejor?"),
        ("user", "Las 10:30 está bien"),
        ("assistant", "Listo, te agendé para el martes a las 10:30 con el Dr. Martínez. Te voy a mandar un recordatorio el día anterior. ¿Necesitás algo más?"),
    ],
    Industry.insurance: [
        ("user", "Buenos días, quiero cotizar un seguro para mi auto"),
        ("assistant", "¡Buenos días! Con gusto. ¿Me podés decir el año y modelo del vehículo?"),
        ("user", "Es una Toyota Hilux 2022"),
        ("assistant", "Excelente vehículo. Para una Hilux 2022, tenemos coberturas desde Gs. 850.000/mes (básica) hasta Gs. 1.800.000/mes (todo riesgo). ¿Querés que te detalle las coberturas?"),
        ("user", "Sí, la completa por favor"),
        ("assistant", "El plan Todo Riesgo incluye: daños propios, robo total/parcial, responsabilidad civil, asistencia 24/7 y auto sustituto. Prima: Gs. 1.750.000/mes. ¿Te envío la propuesta formal?"),
    ],
    Industry.realestate: [
        ("user", "Hola, busco un apartamento en Asunción, presupuesto hasta 120.000 USD"),
        ("assistant", "¡Hola! Tenemos varias opciones. ¿Cuántas habitaciones necesitás y preferís zona norte o céntrica?"),
        ("user", "2 dormitorios, zona Carmelitas o Villa Morra"),
        ("assistant", "Perfecto. Tengo 3 opciones en esa zona entre 95.000 y 118.000 USD. Todos con garage y amenities. ¿Querés que te pase las fotos y coordine una visita?"),
        ("user", "Sí, me interesa verlos este fin de semana"),
        ("assistant", "Genial. Te armé una agenda para el sábado: 10hs Carmelitas, 11:30 Villa Morra 1 y 13hs Villa Morra 2. ¿Te va bien eso?"),
    ],
    Industry.education: [
        ("user", "Hola, quiero información sobre la carrera de Sistemas"),
        ("assistant", "¡Hola! La Tecnicatura en Sistemas tiene duración de 2 años y medio. Modalidad presencial y virtual disponible. Arancel: Gs. 450.000/mes. ¿Querés más detalles?"),
        ("user", "Sí, ¿cuándo son las inscripciones?"),
        ("assistant", "Las inscripciones para el ciclo 2025 están abiertas hasta el 28 de febrero. El proceso es online, solo necesitás tu cédula y diploma de bachillerato. ¿Empezamos?"),
        ("user", "Sí, ¿cómo hago?"),
        ("assistant", "Te mando el link del formulario ahora mismo. Una vez que lo completés, te voy a contactar en menos de 24hs para confirmar tu vacante. ¡Bienvenido al ITP!"),
    ],
}


# ─── Función principal de seed ────────────────────────────────────────────────

async def seed_demo_data(db: AsyncSession, industry: Industry, tenant_id: uuid.UUID) -> dict:
    """
    Carga datos de demo para un tenant existente según su industria.
    Crea: usuario admin + 50 contactos + deals + conversaciones + timeline + agent_config.
    """
    config = INDUSTRY_CONFIGS[industry]

    # 1. Crear usuario admin demo si no existe
    result = await db.execute(
        select(User).where(User.tenant_id == tenant_id, User.role == Role.admin)
    )
    admin_user = result.scalar_one_or_none()

    if not admin_user:
        admin_user = User(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            email=config.get("admin_email", f"admin@{config['tenant_slug']}.com"),
            full_name="Admin Demo",
            hashed_password=hash_password("demo1234"),
            role=Role.admin,
            is_active=True,
        )
        db.add(admin_user)
        await db.flush()

    # 2. Crear agente adicional
    agent_user = User(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        email=f"agente@{config['tenant_slug']}.com",
        full_name="Agente Demo",
        hashed_password=hash_password("demo1234"),
        role=Role.agent,
        is_active=True,
    )
    db.add(agent_user)
    await db.flush()

    # 3. Configuración del agente IA
    agent_config = AgentConfig(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        name=config["agent_name"],
        industry=industry.value,
        enabled=True,
        model="gpt-4o",
        temperature=0.7,
        system_prompt=config["system_prompt"],
        tools=config["tools"],
        total_conversations=0,
        resolved_by_ai=0,
    )
    db.add(agent_config)
    await db.flush()

    # 4. Generar 50 contactos
    stages = config["pipeline_stages"]
    contacts_created = []
    deals_created = []
    conversations_created = 0

    for i in range(50):
        full_name, _ = _random_name()
        created_at = _random_date_ago(180)

        contact = Contact(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            full_name=full_name,
            document_number=_random_cedula(),
            phone_whatsapp=_random_phone(),
            email=_random_email(full_name),
            city=random.choice(CIUDADES_PY),
            lead_source=random.choice(LEAD_SOURCES),
            assigned_agent_id=random.choice([admin_user.id, agent_user.id, None]),
            custom_fields=config["custom_fields_contacts"](),
            score=random.randint(10, 95),
            status=ContactStatus.active if random.random() > 0.1 else ContactStatus.inactive,
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(contact)
        await db.flush()
        contacts_created.append(contact)

        # 4a. Timeline: creación del contacto
        db.add(Timeline(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            contact_id=contact.id,
            event_type="contact_created",
            description=f"Contacto creado via {contact.lead_source.value}",
            actor_id=admin_user.id,
            actor_name="Admin Demo",
            created_at=created_at,
        ))

        # 4b. Event global
        db.add(Event(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            type=EventType.contact_created,
            entity_id=contact.id,
            entity_type=EntityType.contact,
            description=f"Nuevo contacto: {full_name} via {contact.lead_source.value}",
            actor_id=admin_user.id,
            created_at=created_at,
        ))

        # 5. Deals (80% de contactos tienen al menos 1 deal)
        if random.random() < 0.8:
            stage = random.choice(stages)
            deal_status = DealStatus.open
            closed_at = None

            if stage == stages[-1]:  # último stage = ganado muchas veces
                if random.random() < 0.6:
                    deal_status = DealStatus.won
                    closed_at = created_at + timedelta(days=random.randint(7, 60))
            elif random.random() < 0.1:
                deal_status = DealStatus.lost

            value = random.choice(config["deal_values"])
            probability = {
                DealStatus.open: random.randint(10, 80),
                DealStatus.won: 100,
                DealStatus.lost: 0,
            }[deal_status]

            # deal_number manual en seed (sin SET LOCAL para RLS)
            deal_num = f"DEAL-{str(i + 1).zfill(4)}"

            deal = Deal(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                contact_id=contact.id,
                deal_number=deal_num,
                stage=stage,
                title=config["deal_title"](full_name, stage),
                value=value,
                currency=config["deal_currency"],
                custom_fields={},
                probability=probability,
                status=deal_status,
                start_date=created_at.date(),
                end_date=None,
                closed_at=closed_at,
                created_at=created_at,
                updated_at=created_at,
            )
            db.add(deal)
            await db.flush()
            deals_created.append(deal)

            # Timeline: deal creado
            db.add(Timeline(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                contact_id=contact.id,
                event_type="deal_created",
                description=f"Deal creado: {deal.title} — etapa {stage}",
                entity_id=deal.id,
                entity_type="deal",
                actor_id=admin_user.id,
                actor_name="Admin Demo",
                metadata={"value": str(value), "currency": config["deal_currency"].value},
                created_at=created_at + timedelta(hours=1),
            ))

            # Event deal_created
            db.add(Event(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                type=EventType.deal_created,
                entity_id=deal.id,
                entity_type=EntityType.deal,
                description=f"Deal creado: {deal.title}",
                actor_id=admin_user.id,
                created_at=created_at + timedelta(hours=1),
            ))

            if deal_status == DealStatus.won:
                db.add(Event(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    type=EventType.deal_won,
                    entity_id=deal.id,
                    entity_type=EntityType.deal,
                    description=f"Deal ganado: {deal.title} — {config['deal_currency'].value} {value:,.0f}",
                    actor_id=admin_user.id,
                    created_at=closed_at or created_at,
                ))

        # 6. Conversaciones (40% de contactos tienen conversación)
        if random.random() < 0.4:
            conv_status = random.choice([
                ConversationStatus.active,
                ConversationStatus.active,
                ConversationStatus.waiting,
                ConversationStatus.human,
                ConversationStatus.closed,
            ])
            conv_created = _random_date_ago(30)

            conversation = Conversation(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                contact_id=contact.id,
                current_agent=config["agent_name"],
                status=conv_status,
                last_message_at=conv_created + timedelta(minutes=random.randint(5, 120)),
                human_agent_id=admin_user.id if conv_status == ConversationStatus.human else None,
                created_at=conv_created,
                updated_at=conv_created,
            )
            db.add(conversation)
            await db.flush()
            conversations_created += 1

            # Mensajes del script demo
            script = DEMO_MESSAGES[industry]
            msg_time = conv_created
            for role_str, content in script:
                msg_time += timedelta(minutes=random.randint(1, 5))
                db.add(Message(
                    id=uuid.uuid4(),
                    conversation_id=conversation.id,
                    tenant_id=tenant_id,
                    role=MessageRole.user if role_str == "user" else MessageRole.assistant,
                    content=content,
                    message_type=MessageType.text,
                    created_at=msg_time,
                ))

            # Timeline: conversación iniciada
            db.add(Timeline(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                contact_id=contact.id,
                event_type="conversation_started",
                description=f"Conversación WhatsApp iniciada con {config['agent_name']}",
                entity_id=conversation.id,
                entity_type="conversation",
                actor_id=None,
                actor_name="Sistema IA",
                created_at=conv_created,
            ))

    # 7. Notificaciones demo para el admin
    notifications_data = [
        (NotificationType.warning, "Conversaciones sin respuesta", f"Hay {random.randint(3, 8)} conversaciones esperando respuesta.", "/conversations"),
        (NotificationType.info, "Nuevos contactos hoy", f"{random.randint(5, 15)} contactos nuevos ingresaron hoy.", "/contacts"),
        (NotificationType.info, "Deal cerrado", f"Se cerró exitosamente un deal por {config['deal_currency'].value} {random.choice(config['deal_values']):,.0f}", "/pipeline"),
        (NotificationType.warning, "Score bajo detectado", "5 contactos tienen score menor a 20 sin actividad en 30 días.", "/contacts"),
    ]
    for ntype, title, message, action_url in notifications_data:
        db.add(Notification(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=admin_user.id,
            type=ntype,
            title=title,
            message=message,
            action_url=action_url,
            is_read=False,
            created_at=_random_date_ago(3),
        ))

    await db.flush()

    return {
        "contacts": len(contacts_created),
        "deals": len(deals_created),
        "conversations": conversations_created,
        "admin_email": admin_user.email,
        "admin_password": "demo1234",
    }


async def create_demo_tenant(db: AsyncSession, industry: Industry) -> tuple[Tenant, dict]:
    """
    Crea un tenant demo completo para la industria dada.
    Usado desde POST /api/demo/seed cuando no existe tenant aún.
    """
    config = INDUSTRY_CONFIGS[industry]

    # Verificar si ya existe
    result = await db.execute(
        select(Tenant).where(Tenant.slug == config["tenant_slug"])
    )
    existing = result.scalar_one_or_none()
    if existing:
        # Limpiar datos anteriores no es scope del seed,
        # simplemente retornamos el tenant existente
        return existing, {"message": "Tenant demo ya existe", "tenant_id": str(existing.id)}

    tenant = Tenant(
        id=uuid.uuid4(),
        name=config["tenant_name"],
        slug=config["tenant_slug"],
        industry=industry,
        primary_color=config["primary_color"],
        plan=Plan.pro,
        is_active=True,
    )
    db.add(tenant)
    await db.flush()

    stats = await seed_demo_data(db, industry, tenant.id)
    await db.commit()

    return tenant, stats


async def seed_all_industries() -> dict:
    """
    Crea los 4 tenants demo (uno por industria) con datos completos.
    Usado desde scripts CLI y para setup inicial del entorno de demo.
    """
    from app.core.database import AsyncSessionLocal

    results = {}
    industries = [Industry.insurance, Industry.healthcare, Industry.realestate, Industry.education]

    async with AsyncSessionLocal() as db:
        for industry in industries:
            try:
                tenant, stats = await create_demo_tenant(db, industry)
                results[industry.value] = {
                    "tenant_id": str(tenant.id),
                    "tenant_name": tenant.name,
                    **stats,
                }
                print(f"✓ {industry.value}: {stats.get('contacts', 0)} contactos, {stats.get('deals', 0)} deals")
            except Exception as e:
                results[industry.value] = {"error": str(e)}
                print(f"✗ {industry.value}: {e}")

    return results
