"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { format } from "date-fns";
import {
  Search,
  LayoutList,
  LayoutGrid,
  Plus,
  Eye,
  Pencil,
  MoreHorizontal,
  X,
  ChevronLeft,
  ChevronRight,
  Users,
  Loader2,
} from "lucide-react";

import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { useContacts, useCreateContact, type ContactFilters } from "@/lib/hooks/use-contacts";
import { useIndustries } from "@/lib/hooks/use-auth";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { EmptyState } from "@/components/shared/EmptyState";
import { TableRowSkeleton } from "@/components/shared/LoadingSkeleton";
import type { LeadSource } from "@/types";

// ─── Lead source config ──────────────────────────────────────────────────────

const LEAD_SOURCE_CONFIG: Record<LeadSource, { label: string; bg: string; text: string; dot: string }> = {
  whatsapp:  { label: "WhatsApp",  bg: "bg-green-500/10",  text: "text-green-400",  dot: "bg-green-400" },
  instagram: { label: "Instagram", bg: "bg-pink-500/10",   text: "text-pink-400",   dot: "bg-pink-400" },
  facebook:  { label: "Facebook",  bg: "bg-blue-500/10",   text: "text-blue-400",   dot: "bg-blue-400" },
  referido:  { label: "Referido",  bg: "bg-violet-500/10", text: "text-violet-400", dot: "bg-violet-400" },
  web:       { label: "Web",       bg: "bg-cyan-500/10",   text: "text-cyan-400",   dot: "bg-cyan-400" },
  otro:      { label: "Otro",      bg: "bg-slate-700",     text: "text-slate-300",  dot: "bg-slate-400" },
};

function LeadSourceBadge({ source }: { source: LeadSource }) {
  const cfg = LEAD_SOURCE_CONFIG[source];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium ${cfg.bg} ${cfg.text}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
      {cfg.label}
    </span>
  );
}

// ─── Score bar ───────────────────────────────────────────────────────────────

function ScoreBar({ score }: { score: number }) {
  const color =
    score >= 70 ? "#22c55e" :
    score >= 40 ? "#f59e0b" :
    "#ef4444";
  return (
    <div className="flex items-center gap-2 min-w-[90px]">
      <div className="flex-1 h-1.5 bg-slate-700 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${score}%`, backgroundColor: color }}
        />
      </div>
      <span className="text-xs font-semibold text-slate-300 w-6 text-right">{score}</span>
    </div>
  );
}

// ─── Action button ───────────────────────────────────────────────────────────

function ActionBtn({
  icon,
  title,
  onClick,
}: {
  icon: React.ReactNode;
  title: string;
  onClick: () => void;
}) {
  return (
    <button
      title={title}
      onClick={onClick}
      className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700 transition"
    >
      {icon}
    </button>
  );
}

// ─── Form field wrapper ──────────────────────────────────────────────────────

function Field({
  label,
  required,
  error,
  children,
}: {
  label: string;
  required?: boolean;
  error?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-slate-300">
        {label}
        {required && <span className="text-red-400 ml-0.5">*</span>}
      </label>
      {children}
      {error && <p className="text-xs text-red-400 mt-1">{error}</p>}
    </div>
  );
}

// ─── Form schema ─────────────────────────────────────────────────────────────

const contactSchema = z.object({
  full_name:        z.string().min(2, "Mínimo 2 caracteres"),
  document_number:  z.string().optional(),
  phone_whatsapp:   z.string().min(8, "Número requerido"),
  email:            z.string().email("Email inválido").optional().or(z.literal("")),
  city:             z.string().optional(),
  lead_source:      z.enum(["whatsapp", "instagram", "facebook", "referido", "web", "otro"] as const),
  cf_especialidad:  z.string().optional(),
  cf_obra_social:   z.string().optional(),
  cf_tipo_seguro:   z.string().optional(),
  cf_tipo_propiedad: z.string().optional(),
  cf_presupuesto:   z.string().optional(),
  cf_carrera:       z.string().optional(),
  cf_modalidad:     z.string().optional(),
});

type ContactFormData = z.infer<typeof contactSchema>;

// ─── Constants ───────────────────────────────────────────────────────────────

const ITEMS_PER_PAGE_OPTIONS = [10, 25, 50];
const ALL_LEAD_SOURCES: LeadSource[] = ["whatsapp", "instagram", "facebook", "referido", "web", "otro"];

// ─── Page ────────────────────────────────────────────────────────────────────

export default function ContactsPage() {
  const router = useRouter();
  const { tenant } = useAuthStore();

  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];
  const { data: industries = [] } = useIndustries();
  const industryTemplate = industries.find((i) => i.id === industry);

  // View
  const [view, setView] = useState<"table" | "kanban">("table");

  // Search + filters
  const [searchRaw, setSearchRaw] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [filterSource, setFilterSource] = useState<LeadSource | "">("");
  const [filterCity, setFilterCity] = useState("");
  const [filterStatus, setFilterStatus] = useState<"active" | "inactive" | "">("");

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(searchRaw), 300);
    return () => clearTimeout(t);
  }, [searchRaw]);

  // Pagination
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(10);

  // Filters object for TanStack Query
  const [filters, setFilters] = useState<ContactFilters>({
    page: 1,
    per_page: 10,
    search: undefined,
    status: undefined,
    lead_source: undefined,
  });

  // Sync filters when search/status/source/page/perPage changes
  useEffect(() => {
    setFilters({
      page,
      per_page: perPage,
      search: debouncedSearch || undefined,
      status: filterStatus || undefined,
      lead_source: filterSource || undefined,
    });
  }, [debouncedSearch, filterStatus, filterSource, page, perPage]);

  // Reset to page 1 when filters change (not page itself)
  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, filterSource, filterCity, filterStatus, perPage]);

  // TanStack Query
  const { data: contactsData, isLoading } = useContacts(filters);
  const contacts = contactsData?.data ?? [];
  const total = contactsData?.total ?? 0;
  const createContactMutation = useCreateContact();

  const totalPages = Math.max(1, Math.ceil(total / perPage));
  const safePage = Math.min(page, totalPages);

  // Selection
  const [selected, setSelected] = useState<Set<string>>(new Set());

  // Sheet
  const [sheetOpen, setSheetOpen] = useState(false);

  const hasFilters = !!debouncedSearch || !!filterSource || !!filterCity || !!filterStatus;

  // Kanban columns derived from API data
  const kanbanCols = [
    { label: "Nuevo",    contacts: contacts.filter((c) => c.score < 40) },
    { label: "Activo",   contacts: contacts.filter((c) => c.status === "active" && c.score >= 40) },
    { label: "Inactivo", contacts: contacts.filter((c) => c.status === "inactive") },
  ];

  const toggleAll = useCallback(() => {
    if (selected.size === contacts.length && contacts.length > 0) {
      setSelected(new Set());
    } else {
      setSelected(new Set(contacts.map((c) => c.id)));
    }
  }, [selected.size, contacts]);

  const toggleOne = useCallback((id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  }, []);

  const clearFilters = () => {
    setSearchRaw("");
    setFilterSource("");
    setFilterCity("");
    setFilterStatus("");
  };

  // Form
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ContactFormData>({
    resolver: zodResolver(contactSchema),
    defaultValues: { lead_source: "whatsapp" },
  });

  const onSubmit = (formData: ContactFormData) => {
    const { cf_especialidad, cf_obra_social, cf_tipo_seguro, cf_tipo_propiedad, cf_presupuesto, cf_carrera, cf_modalidad, ...baseFields } = formData;
    const custom_fields: Record<string, string> = {};
    if (cf_especialidad) custom_fields.especialidad = cf_especialidad;
    if (cf_obra_social) custom_fields.obra_social = cf_obra_social;
    if (cf_tipo_seguro) custom_fields.tipo_seguro = cf_tipo_seguro;
    if (cf_tipo_propiedad) custom_fields.tipo_propiedad = cf_tipo_propiedad;
    if (cf_presupuesto) custom_fields.presupuesto = cf_presupuesto;
    if (cf_carrera) custom_fields.carrera = cf_carrera;
    if (cf_modalidad) custom_fields.modalidad = cf_modalidad;

    createContactMutation.mutate(
      { ...baseFields, email: baseFields.email || undefined, custom_fields },
      {
        onSuccess: () => {
          reset();
          setSheetOpen(false);
        },
      }
    );
  };

  const inputCls =
    "w-full bg-slate-800 border border-slate-700 text-white placeholder-slate-500 rounded-xl px-4 py-2.5 text-sm outline-none focus:ring-1 focus:ring-slate-500 transition";

  const selectCls =
    "bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2.5 text-sm outline-none cursor-pointer hover:border-slate-600 transition";

  return (
    <div className="min-h-screen bg-[#0F172A] p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{cfg.contactsLabel}</h1>
          <p className="text-slate-400 text-sm mt-0.5">
            {total} contactos en total
          </p>
        </div>
        <div className="flex items-center gap-3">
          {/* View toggle */}
          <div className="flex items-center bg-slate-800 border border-slate-700/50 rounded-xl p-1">
            <button
              onClick={() => setView("table")}
              title="Vista tabla"
              className={`p-2 rounded-lg transition ${
                view === "table"
                  ? "bg-slate-700 text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              <LayoutList size={16} />
            </button>
            <button
              onClick={() => setView("kanban")}
              title="Vista kanban"
              className={`p-2 rounded-lg transition ${
                view === "kanban"
                  ? "bg-slate-700 text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              <LayoutGrid size={16} />
            </button>
          </div>

          <button
            onClick={() => setSheetOpen(true)}
            className="flex items-center gap-2 text-white rounded-xl px-4 py-2.5 font-medium text-sm hover:opacity-90 transition"
            style={{ backgroundColor: cfg.colorHex }}
          >
            <Plus size={16} />
            Nuevo {cfg.contactLabel}
          </button>
        </div>
      </div>

      {/* Search + Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px] max-w-sm">
          <Search
            size={15}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none"
          />
          <input
            type="text"
            placeholder={`Buscar ${cfg.contactsLabel.toLowerCase()}...`}
            value={searchRaw}
            onChange={(e) => setSearchRaw(e.target.value)}
            className={`${inputCls} pl-9`}
          />
        </div>

        <select
          value={filterSource}
          onChange={(e) => setFilterSource(e.target.value as LeadSource | "")}
          className={selectCls}
        >
          <option value="">Todas las fuentes</option>
          {ALL_LEAD_SOURCES.map((s) => (
            <option key={s} value={s}>
              {LEAD_SOURCE_CONFIG[s].label}
            </option>
          ))}
        </select>

        <select
          value={filterCity}
          onChange={(e) => setFilterCity(e.target.value)}
          className={selectCls}
        >
          <option value="">Todas las ciudades</option>
        </select>

        <select
          value={filterStatus}
          onChange={(e) =>
            setFilterStatus(e.target.value as "active" | "inactive" | "")
          }
          className={selectCls}
        >
          <option value="">Todos los estados</option>
          <option value="active">Activo</option>
          <option value="inactive">Inactivo</option>
        </select>

        {hasFilters && (
          <button
            onClick={clearFilters}
            className="flex items-center gap-1.5 text-slate-400 hover:text-white text-sm px-3 py-2.5 rounded-xl border border-slate-700 hover:border-slate-500 transition"
          >
            <X size={14} />
            Limpiar filtros
          </button>
        )}
      </div>

      {/* Content */}
      <AnimatePresence mode="wait">
        {isLoading ? (
          <motion.div
            key="skeleton"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="rounded-2xl border border-slate-700/50 bg-slate-800/60 overflow-hidden"
          >
            <table className="w-full">
              <tbody>
                {Array.from({ length: 6 }).map((_, i) => (
                  <TableRowSkeleton key={i} cols={7} />
                ))}
              </tbody>
            </table>
          </motion.div>
        ) : view === "table" ? (
          <motion.div
            key="table"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
          >
            {contacts.length === 0 ? (
              <EmptyState
                icon={<Users size={32} />}
                title="Sin resultados"
                description="No se encontraron contactos con los filtros actuales."
                action={
                  hasFilters ? (
                    <button
                      onClick={clearFilters}
                      className="text-sm px-4 py-2 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-400 transition"
                    >
                      Limpiar filtros
                    </button>
                  ) : undefined
                }
              />
            ) : (
              <>
                <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-slate-700/50">
                          <th className="px-4 py-3 text-left w-10">
                            <input
                              type="checkbox"
                              checked={
                                selected.size === contacts.length &&
                                contacts.length > 0
                              }
                              onChange={toggleAll}
                              className="w-4 h-4 rounded accent-blue-500 cursor-pointer"
                            />
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            Contacto
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            WhatsApp
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            Score IA
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            Estado
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            Fecha
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">
                            Acciones
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-700/30">
                        {contacts.map((contact) => (
                          <tr
                            key={contact.id}
                            onClick={() =>
                              router.push(`/contacts/${contact.id}`)
                            }
                            className="hover:bg-slate-800/80 transition cursor-pointer group"
                          >
                            <td
                              className="px-4 py-3 w-10"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <input
                                type="checkbox"
                                checked={selected.has(contact.id)}
                                onChange={() => toggleOne(contact.id)}
                                className="w-4 h-4 rounded accent-blue-500 cursor-pointer"
                              />
                            </td>
                            <td className="px-4 py-3">
                              <div className="flex items-center gap-3">
                                <ContactAvatar
                                  name={contact.full_name}
                                  colorHex={cfg.colorHex}
                                  size="md"
                                />
                                <div>
                                  <p className="text-white font-semibold text-sm">
                                    {contact.full_name}
                                  </p>
                                  <div className="mt-0.5">
                                    <LeadSourceBadge
                                      source={contact.lead_source}
                                    />
                                  </div>
                                </div>
                              </div>
                            </td>
                            <td
                              className="px-4 py-3"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <a
                                href={`https://wa.me/${contact.phone_whatsapp.replace(/\D/g, "")}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="flex items-center gap-1.5 text-green-400 hover:text-green-300 text-sm transition"
                              >
                                <WhatsAppIcon />
                                {contact.phone_whatsapp}
                              </a>
                            </td>
                            <td className="px-4 py-3">
                              <ScoreBar score={contact.score} />
                            </td>
                            <td className="px-4 py-3">
                              <StatusBadge status={contact.status} />
                            </td>
                            <td className="px-4 py-3 text-slate-400 text-sm">
                              {format(
                                new Date(contact.created_at),
                                "dd/MM/yyyy"
                              )}
                            </td>
                            <td
                              className="px-4 py-3"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition">
                                <ActionBtn
                                  icon={<Eye size={14} />}
                                  title="Ver detalle"
                                  onClick={() =>
                                    router.push(`/contacts/${contact.id}`)
                                  }
                                />
                                <ActionBtn
                                  icon={<Pencil size={14} />}
                                  title="Editar"
                                  onClick={() =>
                                    toast.info("Editar — próximamente")
                                  }
                                />
                                <ActionBtn
                                  icon={<Plus size={14} />}
                                  title="Nueva operación"
                                  onClick={() =>
                                    toast.info("Nueva operación — próximamente")
                                  }
                                />
                                <ActionBtn
                                  icon={<MoreHorizontal size={14} />}
                                  title="Más opciones"
                                  onClick={() =>
                                    toast.info("Más opciones — próximamente")
                                  }
                                />
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Pagination */}
                <div className="flex items-center justify-between flex-wrap gap-3 mt-4">
                  <div className="flex items-center gap-2 text-sm text-slate-400">
                    <span>
                      Mostrando {(safePage - 1) * perPage + 1}–
                      {Math.min(safePage * perPage, total)} de{" "}
                      {total} contactos
                    </span>
                    <select
                      value={perPage}
                      onChange={(e) => setPerPage(Number(e.target.value))}
                      className="bg-slate-800 border border-slate-700 text-white rounded-lg px-2 py-1 text-xs outline-none ml-2 cursor-pointer"
                    >
                      {ITEMS_PER_PAGE_OPTIONS.map((n) => (
                        <option key={n} value={n}>
                          {n} por página
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                      disabled={safePage === 1}
                      className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 disabled:opacity-30 disabled:cursor-not-allowed transition"
                    >
                      <ChevronLeft size={16} />
                    </button>
                    {Array.from(
                      { length: Math.min(totalPages, 7) },
                      (_, i) => i + 1
                    ).map((n) => (
                      <button
                        key={n}
                        onClick={() => setPage(n)}
                        className={`w-8 h-8 rounded-lg text-sm font-medium transition ${
                          n === safePage
                            ? "text-white"
                            : "text-slate-400 hover:text-white hover:bg-slate-800"
                        }`}
                        style={
                          n === safePage
                            ? { backgroundColor: cfg.colorHex }
                            : {}
                        }
                      >
                        {n}
                      </button>
                    ))}
                    <button
                      onClick={() =>
                        setPage((p) => Math.min(totalPages, p + 1))
                      }
                      disabled={safePage === totalPages}
                      className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 disabled:opacity-30 disabled:cursor-not-allowed transition"
                    >
                      <ChevronRight size={16} />
                    </button>
                  </div>
                </div>
              </>
            )}
          </motion.div>
        ) : (
          /* Kanban view */
          <motion.div
            key="kanban"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="grid grid-cols-1 md:grid-cols-3 gap-4"
          >
            {kanbanCols.map((col) => (
              <div
                key={col.label}
                className="rounded-2xl bg-slate-800/60 border border-slate-700/50 p-4"
              >
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-semibold text-white">
                    {col.label}
                  </h3>
                  <span className="text-xs bg-slate-700 text-slate-300 rounded-full px-2 py-0.5">
                    {col.contacts.length}
                  </span>
                </div>
                <div className="space-y-3">
                  {col.contacts.length === 0 ? (
                    <p className="text-slate-500 text-xs text-center py-8">
                      Sin contactos
                    </p>
                  ) : (
                    col.contacts.map((contact, i) => (
                      <motion.div
                        key={contact.id}
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.04 }}
                        onClick={() =>
                          router.push(`/contacts/${contact.id}`)
                        }
                        className="bg-slate-900/60 border border-slate-700/40 rounded-xl p-3 cursor-pointer hover:border-slate-600 transition space-y-2"
                      >
                        <div className="flex items-center gap-2">
                          <ContactAvatar
                            name={contact.full_name}
                            colorHex={cfg.colorHex}
                            size="sm"
                          />
                          <span className="text-sm font-medium text-white truncate">
                            {contact.full_name}
                          </span>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                          <LeadSourceBadge source={contact.lead_source} />
                          <ScoreBar score={contact.score} />
                        </div>
                        {contact.city && (
                          <p className="text-xs text-slate-500">
                            {contact.city}
                          </p>
                        )}
                      </motion.div>
                    ))
                  )}
                </div>
              </div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Sheet: Nuevo contacto */}
      <AnimatePresence>
        {sheetOpen && (
          <>
            <motion.div
              key="backdrop"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSheetOpen(false)}
              className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
            />
            <motion.div
              key="sheet"
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", damping: 28, stiffness: 260 }}
              className="fixed right-0 top-0 h-full w-full max-w-[480px] bg-slate-900 border-l border-slate-700/50 z-50 flex flex-col shadow-2xl"
            >
              {/* Sheet header */}
              <div className="flex items-center justify-between px-6 py-5 border-b border-slate-700/50 flex-shrink-0">
                <div>
                  <h2 className="text-lg font-semibold text-white">
                    Nuevo {cfg.contactLabel}
                  </h2>
                  <p className="text-slate-400 text-xs mt-0.5">
                    Completá los datos del contacto
                  </p>
                </div>
                <button
                  onClick={() => setSheetOpen(false)}
                  className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                >
                  <X size={18} />
                </button>
              </div>

              {/* Sheet body */}
              <div className="flex-1 overflow-y-auto px-6 py-5">
                <form
                  id="new-contact-form"
                  onSubmit={handleSubmit(onSubmit)}
                  className="space-y-4"
                >
                  <Field
                    label="Nombre completo"
                    required
                    error={errors.full_name?.message}
                  >
                    <input
                      {...register("full_name")}
                      placeholder="Ej. María González"
                      className={inputCls}
                    />
                  </Field>

                  <Field
                    label="WhatsApp"
                    required
                    error={errors.phone_whatsapp?.message}
                  >
                    <input
                      {...register("phone_whatsapp")}
                      placeholder="+595 9XX XXX XXX"
                      className={inputCls}
                    />
                  </Field>

                  <Field
                    label="Nro. de documento"
                    error={errors.document_number?.message}
                  >
                    <input
                      {...register("document_number")}
                      placeholder="X.XXX.XXX"
                      className={inputCls}
                    />
                  </Field>

                  <Field label="Email" error={errors.email?.message}>
                    <input
                      {...register("email")}
                      type="email"
                      placeholder="correo@ejemplo.com"
                      className={inputCls}
                    />
                  </Field>

                  <Field label="Ciudad" error={errors.city?.message}>
                    <input
                      {...register("city")}
                      placeholder="Asunción"
                      className={inputCls}
                    />
                  </Field>

                  <Field
                    label="Fuente"
                    required
                    error={errors.lead_source?.message}
                  >
                    <select
                      {...register("lead_source")}
                      className={`${inputCls} cursor-pointer`}
                    >
                      {ALL_LEAD_SOURCES.map((s) => (
                        <option key={s} value={s}>
                          {LEAD_SOURCE_CONFIG[s].label}
                        </option>
                      ))}
                    </select>
                  </Field>

                  {/* Dynamic custom fields */}
                  {industryTemplate &&
                    industryTemplate.custom_fields.length > 0 && (
                      <div className="pt-3 border-t border-slate-700/50 space-y-4">
                        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                          Campos personalizados
                        </p>
                        {industryTemplate.custom_fields.map((cf) => {
                          const key =
                            `cf_${cf.key}` as keyof ContactFormData;
                          if (cf.type === "select" && cf.options) {
                            return (
                              <Field
                                key={cf.key}
                                label={cf.label}
                                required={cf.required}
                              >
                                <select
                                  {...register(key)}
                                  className={`${inputCls} cursor-pointer`}
                                >
                                  <option value="">Seleccionar...</option>
                                  {cf.options.map((o) => (
                                    <option key={o} value={o}>
                                      {o}
                                    </option>
                                  ))}
                                </select>
                              </Field>
                            );
                          }
                          return (
                            <Field
                              key={cf.key}
                              label={cf.label}
                              required={cf.required}
                            >
                              <input
                                {...register(key)}
                                type={cf.type === "number" ? "number" : "text"}
                                placeholder={cf.label}
                                className={inputCls}
                              />
                            </Field>
                          );
                        })}
                      </div>
                    )}
                </form>
              </div>

              {/* Sheet footer */}
              <div className="px-6 py-4 border-t border-slate-700/50 flex gap-3 flex-shrink-0">
                <button
                  type="button"
                  onClick={() => setSheetOpen(false)}
                  className="flex-1 py-2.5 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-400 text-sm font-medium transition"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  form="new-contact-form"
                  disabled={createContactMutation.isPending}
                  className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-white text-sm font-semibold hover:opacity-90 disabled:opacity-60 transition"
                  style={{ backgroundColor: cfg.colorHex }}
                >
                  {createContactMutation.isPending ? (
                    <Loader2 size={16} className="animate-spin" />
                  ) : (
                    <Plus size={16} />
                  )}
                  {createContactMutation.isPending ? "Guardando..." : `Crear ${cfg.contactLabel}`}
                </button>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}

// ─── WhatsApp SVG icon ───────────────────────────────────────────────────────

function WhatsAppIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="currentColor"
      className="w-4 h-4 flex-shrink-0"
    >
      <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z" />
    </svg>
  );
}
