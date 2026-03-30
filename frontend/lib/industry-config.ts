/**
 * Configuración visual y de navegación por industria.
 * Fuente única para colores, iconos, etiquetas y términos.
 */
import type { Industry } from "@/types";

export interface IndustryConfig {
  id: Industry;
  name: string;
  description: string;
  color: string;
  colorHex: string;
  gradient: string;
  bgLight: string;
  icon: string;
  contactLabel: string;
  contactsLabel: string;
  dealLabel: string;
  dealsLabel: string;
  agents: string[];
  navItems: {
    href: string;
    label: string;
    icon: string;
  }[];
}

export const INDUSTRY_CONFIG: Record<Industry, IndustryConfig> = {
  healthcare: {
    id: "healthcare",
    name: "Salud",
    description: "Clínicas, consultorios y centros médicos",
    color: "text-blue-400",
    colorHex: "#3B82F6",
    gradient: "from-blue-600 to-blue-800",
    bgLight: "bg-blue-500/10",
    icon: "🏥",
    contactLabel: "Paciente",
    contactsLabel: "Pacientes",
    dealLabel: "Consulta",
    dealsLabel: "Consultas",
    agents: ["HealthcareAgent", "AppointmentAgent", "FollowUpAgent"],
    navItems: [
      { href: "/dashboard", label: "Dashboard", icon: "LayoutDashboard" },
      { href: "/contacts", label: "Pacientes", icon: "Users" },
      { href: "/pipeline", label: "Consultas", icon: "Stethoscope" },
      { href: "/conversations", label: "Conversaciones", icon: "MessageSquare" },
      { href: "/agents", label: "Agentes IA", icon: "Bot" },
      { href: "/settings", label: "Configuración", icon: "Settings" },
    ],
  },
  insurance: {
    id: "insurance",
    name: "Seguros",
    description: "Aseguradoras, brokers y agencias",
    color: "text-emerald-400",
    colorHex: "#10B981",
    gradient: "from-emerald-600 to-emerald-800",
    bgLight: "bg-emerald-500/10",
    icon: "🛡️",
    contactLabel: "Cliente",
    contactsLabel: "Clientes",
    dealLabel: "Póliza",
    dealsLabel: "Pólizas",
    agents: ["InsuranceAgent", "QuoteAgent", "RenewalAgent"],
    navItems: [
      { href: "/dashboard", label: "Dashboard", icon: "LayoutDashboard" },
      { href: "/contacts", label: "Clientes", icon: "Users" },
      { href: "/pipeline", label: "Pólizas", icon: "Shield" },
      { href: "/conversations", label: "Conversaciones", icon: "MessageSquare" },
      { href: "/agents", label: "Agentes IA", icon: "Bot" },
      { href: "/settings", label: "Configuración", icon: "Settings" },
    ],
  },
  realestate: {
    id: "realestate",
    name: "Inmobiliaria",
    description: "Inmobiliarias, constructoras y agentes",
    color: "text-amber-400",
    colorHex: "#F59E0B",
    gradient: "from-amber-600 to-amber-800",
    bgLight: "bg-amber-500/10",
    icon: "🏠",
    contactLabel: "Cliente",
    contactsLabel: "Clientes",
    dealLabel: "Propiedad",
    dealsLabel: "Propiedades",
    agents: ["RealEstateAgent", "PropertyAgent", "VisitAgent"],
    navItems: [
      { href: "/dashboard", label: "Dashboard", icon: "LayoutDashboard" },
      { href: "/contacts", label: "Clientes", icon: "Users" },
      { href: "/pipeline", label: "Propiedades", icon: "Building2" },
      { href: "/conversations", label: "Conversaciones", icon: "MessageSquare" },
      { href: "/agents", label: "Agentes IA", icon: "Bot" },
      { href: "/settings", label: "Configuración", icon: "Settings" },
    ],
  },
  education: {
    id: "education",
    name: "Educación",
    description: "Universidades, institutos y academias",
    color: "text-violet-400",
    colorHex: "#8B5CF6",
    gradient: "from-violet-600 to-violet-800",
    bgLight: "bg-violet-500/10",
    icon: "🎓",
    contactLabel: "Estudiante",
    contactsLabel: "Estudiantes",
    dealLabel: "Matrícula",
    dealsLabel: "Matrículas",
    agents: ["EducationAgent", "EnrollmentAgent", "AdmissionAgent"],
    navItems: [
      { href: "/dashboard", label: "Dashboard", icon: "LayoutDashboard" },
      { href: "/contacts", label: "Estudiantes", icon: "Users" },
      { href: "/pipeline", label: "Matrículas", icon: "GraduationCap" },
      { href: "/conversations", label: "Conversaciones", icon: "MessageSquare" },
      { href: "/agents", label: "Agentes IA", icon: "Bot" },
      { href: "/settings", label: "Configuración", icon: "Settings" },
    ],
  },
};

export function getIndustryConfig(industry: Industry): IndustryConfig {
  return INDUSTRY_CONFIG[industry];
}
