"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  DragDropContext,
  Droppable,
  Draggable,
  DropResult,
} from "@hello-pangea/dnd";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import {
  Plus,
  LayoutGrid,
  List,
  ChevronUp,
  ChevronDown,
  X,
  Search,
  Calendar,
  DollarSign,
  TrendingUp,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { usePipeline, useCreateDeal, useMoveStage } from "@/lib/hooks/use-pipeline";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { StatusBadge } from "@/components/shared/StatusBadge";

// ─── Types ───────────────────────────────────────────────────────────────────

interface Deal {
  id: string;
  deal_number: string;
  title: string;
  contact_name: string;
  contact_id: string;
  stage: string;
  value: number;
  probability: number;
  status: "open" | "won" | "lost";
  created_at: string;
  days_in_stage: number;
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function formatGs(value: number): string {
  return "Gs. " + value.toLocaleString("es-PY");
}

function getProbabilityColor(p: number): string {
  if (p >= 80) return "#10B981";
  if (p >= 55) return "#F59E0B";
  return "#EF4444";
}

// ─── Zod Schema ───────────────────────────────────────────────────────────────

const dealSchema = z.object({
  contact_id: z.string().min(1, "Seleccioná un contacto"),
  contact_name: z.string().min(1),
  title: z.string().min(3, "Mínimo 3 caracteres"),
  stage: z.string().min(1, "Seleccioná una etapa"),
  value: z.coerce.number().min(1, "El valor es requerido"),
  currency: z.enum(["PYG", "USD", "ARS"]),
  start_date: z.string().optional(),
});

type DealForm = z.infer<typeof dealSchema>;

// ─── Skeleton ─────────────────────────────────────────────────────────────────

function KanbanSkeleton() {
  return (
    <div className="flex gap-4 overflow-x-auto pb-4">
      {[1, 2, 3, 4].map((col) => (
        <div
          key={col}
          className="min-w-[260px] w-[260px] flex-shrink-0 bg-slate-800/60 rounded-2xl p-4 border border-slate-700/50"
        >
          <div className="h-5 bg-slate-700 rounded-lg w-24 mb-1 animate-pulse" />
          <div className="h-3 bg-slate-700/60 rounded-lg w-16 mb-4 animate-pulse" />
          {[1, 2, 3].map((card) => (
            <div
              key={card}
              className="bg-slate-700/50 rounded-xl p-4 mb-2 animate-pulse"
            >
              <div className="h-3 bg-slate-600 rounded w-20 mb-2" />
              <div className="h-4 bg-slate-600 rounded w-full mb-1" />
              <div className="h-4 bg-slate-600 rounded w-3/4 mb-3" />
              <div className="h-3 bg-slate-600 rounded w-1/2 mb-2" />
              <div className="h-3 bg-slate-600 rounded w-2/3" />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

// ─── Deal Card ────────────────────────────────────────────────────────────────

interface DealCardProps {
  deal: Deal;
  index: number;
  colorHex: string;
}

function DealCard({ deal, index, colorHex }: DealCardProps) {
  return (
    <Draggable draggableId={deal.id} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          className={`bg-slate-800 rounded-xl p-4 border mb-2 cursor-grab active:cursor-grabbing transition-all select-none ${
            snapshot.isDragging
              ? "shadow-2xl shadow-black/50 scale-105 rotate-1"
              : "border-slate-700/50 hover:shadow-lg"
          }`}
          style={{
            ...provided.draggableProps.style,
            borderColor: snapshot.isDragging ? colorHex + "60" : undefined,
          }}
        >
          {/* Row 1 */}
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-slate-500 font-mono">
              {deal.deal_number}
            </span>
            <span
              className="text-xs font-semibold px-2 py-0.5 rounded-full"
              style={{
                backgroundColor: getProbabilityColor(deal.probability) + "20",
                color: getProbabilityColor(deal.probability),
              }}
            >
              {deal.probability}%
            </span>
          </div>

          {/* Row 2: title */}
          <p className="text-sm font-medium text-white leading-snug mb-3 line-clamp-2">
            {deal.title}
          </p>

          {/* Row 3: contact */}
          <div className="flex items-center gap-2 mb-3">
            <ContactAvatar name={deal.contact_name} size="sm" />
            <span className="text-xs text-slate-400 truncate">
              {deal.contact_name}
            </span>
          </div>

          {/* Row 4: value + days */}
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-white">
              {formatGs(deal.value)}
            </span>
            <span className="text-xs bg-slate-700 text-slate-400 px-2 py-0.5 rounded-full">
              {deal.days_in_stage}d
            </span>
          </div>
        </div>
      )}
    </Draggable>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function PipelinePage() {
  const { tenant } = useAuthStore();
  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];

  const { data: pipelineData, isLoading } = usePipeline();
  const moveStage = useMoveStage();
  const createDealMutation = useCreateDeal();

  // Build local stages from API data for DnD
  const [stages, setStages] = useState<Record<string, Deal[]>>({});

  useEffect(() => {
    if (pipelineData?.stages) {
      const newStages: Record<string, Deal[]> = {};
      pipelineData.stages.forEach((s) => {
        newStages[s.name] = s.deals;
      });
      setStages(newStages);
    }
  }, [pipelineData]);

  const [viewMode, setViewMode] = useState<"kanban" | "list">("kanban");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [sortField, setSortField] = useState<"value" | "probability">("value");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [contactSearch, setContactSearch] = useState("");
  const [showContactDropdown, setShowContactDropdown] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm<DealForm>({
    resolver: zodResolver(dealSchema),
    defaultValues: { currency: "PYG" },
  });

  const watchedContactName = watch("contact_name") ?? "";

  const stageNames = pipelineData?.stages.map((s) => s.name) ?? Object.keys(stages);

  const allDeals: Deal[] = stageNames.flatMap((name) => stages[name] ?? []);

  const getStageDeals = (stage: string): Deal[] => stages[stage] ?? [];

  const getStageTotal = (stage: string) =>
    getStageDeals(stage).reduce((s, d) => s + d.value, 0);

  const handleDragEnd = (result: DropResult) => {
    const { source, destination, draggableId } = result;
    if (!destination || source.droppableId === destination.droppableId) return;

    // Update local state immediately (optimistic)
    setStages((prev) => {
      const sourceDeals = [...(prev[source.droppableId] ?? [])];
      const destDeals = [...(prev[destination.droppableId] ?? [])];
      const [moved] = sourceDeals.splice(source.index, 1);
      destDeals.splice(destination.index, 0, moved);
      return {
        ...prev,
        [source.droppableId]: sourceDeals,
        [destination.droppableId]: destDeals,
      };
    });

    // Persist to API
    moveStage.mutate({ dealId: draggableId, newStage: destination.droppableId });
  };

  const sortedDeals = [...allDeals].sort((a, b) => {
    const mult = sortDir === "asc" ? 1 : -1;
    return (a[sortField] - b[sortField]) * mult;
  });

  const toggleSort = (field: "value" | "probability") => {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir("desc");
    }
  };

  const onSubmit = (data: DealForm) => {
    const payload = {
      contact_id: data.contact_id,
      contact_name: data.contact_name,
      title: data.title,
      stage: data.stage,
      value: data.value,
      currency: data.currency,
      start_date: data.start_date,
    };
    createDealMutation.mutate(payload, {
      onSuccess: () => {
        toast.success("Deal creado exitosamente");
        reset();
        setContactSearch("");
        setSheetOpen(false);
      },
      onError: () => {
        toast.error("Error al crear el deal");
      },
    });
  };

  const totalValue = allDeals.reduce((s, d) => s + d.value, 0);

  // Contacts from pipeline API or empty for search
  const contacts: Array<{ id: string; full_name: string; phone_whatsapp?: string }> =
    pipelineData?.contacts ?? [];

  const filteredContacts = contacts.filter((c) =>
    c.full_name.toLowerCase().includes(contactSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-4">
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold text-white">
            Pipeline de {cfg.dealsLabel}
          </h1>
          <p className="text-slate-400 text-sm mt-0.5">
            {allDeals.length} deals activos &middot;{" "}
            <span className="text-white font-medium">{formatGs(totalValue)}</span>
          </p>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          {/* View toggle */}
          <div className="flex bg-slate-800 border border-slate-700/50 rounded-xl p-0.5 gap-0.5">
            <button
              onClick={() => setViewMode("kanban")}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
              style={
                viewMode === "kanban"
                  ? { backgroundColor: cfg.colorHex + "25", color: cfg.colorHex }
                  : { color: "#94a3b8" }
              }
            >
              <LayoutGrid className="w-3.5 h-3.5" />
              Kanban
            </button>
            <button
              onClick={() => setViewMode("list")}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all"
              style={
                viewMode === "list"
                  ? { backgroundColor: cfg.colorHex + "25", color: cfg.colorHex }
                  : { color: "#94a3b8" }
              }
            >
              <List className="w-3.5 h-3.5" />
              Lista
            </button>
          </div>

          {/* New deal */}
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => setSheetOpen(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold text-white"
            style={{ backgroundColor: cfg.colorHex }}
          >
            <Plus className="w-4 h-4" />
            Nuevo deal
          </motion.button>
        </div>
      </div>

      {/* ── Content ────────────────────────────────────────────────────── */}
      {isLoading ? (
        <KanbanSkeleton />
      ) : viewMode === "kanban" ? (
        /* Kanban board */
        <DragDropContext onDragEnd={handleDragEnd}>
          <div className="flex gap-4 overflow-x-auto pb-6 min-h-[calc(100vh-220px)]">
            {stageNames.map((stage, stageIdx) => {
              const stageDeals = getStageDeals(stage);
              const stageTotal = getStageTotal(stage);

              return (
                <motion.div
                  key={stage}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: stageIdx * 0.07 }}
                  className="min-w-[260px] w-[260px] flex-shrink-0 flex flex-col rounded-2xl bg-slate-800/60 border border-slate-700/50 overflow-hidden"
                >
                  {/* Top accent */}
                  <div
                    className="h-1 flex-shrink-0"
                    style={{ backgroundColor: cfg.colorHex }}
                  />

                  {/* Column header */}
                  <div className="px-4 pt-3 pb-3 border-b border-slate-700/30">
                    <div className="flex items-center justify-between mb-0.5">
                      <span className="text-sm font-semibold text-white">
                        {stage}
                      </span>
                      <span
                        className="text-xs font-bold px-2 py-0.5 rounded-full"
                        style={{
                          backgroundColor: cfg.colorHex + "20",
                          color: cfg.colorHex,
                        }}
                      >
                        {stageDeals.length}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500">
                      {formatGs(stageTotal)}
                    </p>
                  </div>

                  {/* Droppable */}
                  <Droppable droppableId={stage}>
                    {(provided, snapshot) => (
                      <div
                        ref={provided.innerRef}
                        {...provided.droppableProps}
                        className="flex-1 p-3 min-h-[200px] transition-colors rounded-b-2xl"
                        style={
                          snapshot.isDraggingOver
                            ? {
                                backgroundColor: cfg.colorHex + "08",
                                outline: `2px dashed ${cfg.colorHex}30`,
                                outlineOffset: "-4px",
                              }
                            : undefined
                        }
                      >
                        {stageDeals.length === 0 ? (
                          <div className="flex flex-col items-center justify-center h-24 text-slate-600 text-xs text-center gap-1">
                            <TrendingUp className="w-5 h-5 opacity-40" />
                            Sin deals
                          </div>
                        ) : (
                          stageDeals.map((deal, idx) => (
                            <DealCard
                              key={deal.id}
                              deal={deal}
                              index={idx}
                              colorHex={cfg.colorHex}
                            />
                          ))
                        )}
                        {provided.placeholder}
                      </div>
                    )}
                  </Droppable>
                </motion.div>
              );
            })}
          </div>
        </DragDropContext>
      ) : (
        /* List view */
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-slate-800/60 rounded-2xl border border-slate-700/50 overflow-hidden"
        >
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-700/50">
                  {(
                    [
                      { label: "Número", key: null },
                      { label: "Título", key: null },
                      { label: "Contacto", key: null },
                      { label: "Etapa", key: null },
                      { label: "Valor", key: "value" as const },
                      { label: "Probabilidad", key: "probability" as const },
                      { label: "Estado", key: null },
                      { label: "Acciones", key: null },
                    ] as Array<{ label: string; key: "value" | "probability" | null }>
                  ).map((col) => (
                    <th
                      key={col.label}
                      className="text-left px-4 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider whitespace-nowrap"
                    >
                      {col.key ? (
                        <button
                          onClick={() => toggleSort(col.key!)}
                          className="flex items-center gap-1 hover:text-white transition-colors"
                        >
                          {col.label}
                          {sortField === col.key ? (
                            sortDir === "asc" ? (
                              <ChevronUp className="w-3.5 h-3.5" />
                            ) : (
                              <ChevronDown className="w-3.5 h-3.5" />
                            )
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5 opacity-30" />
                          )}
                        </button>
                      ) : (
                        col.label
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {sortedDeals.map((deal, i) => (
                  <motion.tr
                    key={deal.id}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.03 }}
                    className="border-b border-slate-700/30 hover:bg-slate-700/20 transition-colors"
                  >
                    <td className="px-4 py-3 text-xs font-mono text-slate-500 whitespace-nowrap">
                      {deal.deal_number}
                    </td>
                    <td className="px-4 py-3 text-sm text-white font-medium max-w-[180px]">
                      <span className="line-clamp-1">{deal.title}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <ContactAvatar name={deal.contact_name} size="sm" />
                        <span className="text-xs text-slate-300 whitespace-nowrap">
                          {deal.contact_name}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className="text-xs px-2.5 py-1 rounded-full font-medium whitespace-nowrap"
                        style={{
                          backgroundColor: cfg.colorHex + "15",
                          color: cfg.colorHex,
                        }}
                      >
                        {deal.stage}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm font-bold text-white whitespace-nowrap">
                      {formatGs(deal.value)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-14 h-1.5 bg-slate-700 rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full transition-all"
                            style={{
                              width: `${deal.probability}%`,
                              backgroundColor: getProbabilityColor(deal.probability),
                            }}
                          />
                        </div>
                        <span
                          className="text-xs font-semibold whitespace-nowrap"
                          style={{ color: getProbabilityColor(deal.probability) }}
                        >
                          {deal.probability}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={deal.status} />
                    </td>
                    <td className="px-4 py-3">
                      <button
                        className="text-xs text-slate-400 hover:text-white transition-colors px-2.5 py-1 rounded-lg hover:bg-slate-700"
                        onClick={() =>
                          toast.info(`Abriendo ${deal.deal_number}...`)
                        }
                      >
                        Ver
                      </button>
                    </td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </motion.div>
      )}

      {/* ── Sheet: Nuevo Deal ───────────────────────────────────────────── */}
      <AnimatePresence>
        {sheetOpen && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/60 z-40"
              onClick={() => setSheetOpen(false)}
            />

            {/* Slide panel */}
            <motion.div
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", stiffness: 400, damping: 40 }}
              className="fixed right-0 top-0 h-full w-[480px] max-w-full bg-slate-900 border-l border-slate-700/50 z-50 flex flex-col shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center justify-between px-6 py-4 border-b border-slate-700/50 flex-shrink-0">
                <div>
                  <h2 className="text-lg font-semibold text-white">
                    Nuevo deal
                  </h2>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Completá los datos del nuevo{" "}
                    {cfg.dealLabel.toLowerCase()}
                  </p>
                </div>
                <button
                  onClick={() => setSheetOpen(false)}
                  className="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Body */}
              <form
                onSubmit={handleSubmit(onSubmit)}
                className="flex-1 overflow-y-auto px-6 py-5 space-y-5"
              >
                {/* Contact search */}
                <div>
                  <label className="text-xs font-medium text-slate-400 block mb-1.5">
                    Contacto
                  </label>
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none" />
                    <input
                      value={contactSearch}
                      onChange={(e) => {
                        setContactSearch(e.target.value);
                        setShowContactDropdown(true);
                        if (!e.target.value) {
                          setValue("contact_id", "");
                          setValue("contact_name", "");
                        }
                      }}
                      onFocus={() => setShowContactDropdown(true)}
                      placeholder="Buscar contacto..."
                      className="w-full pl-9 pr-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm placeholder-slate-500 outline-none transition-colors"
                      style={
                        {
                          focusBorderColor: cfg.colorHex,
                        } as React.CSSProperties
                      }
                    />
                    <AnimatePresence>
                      {showContactDropdown && contactSearch && (
                        <motion.div
                          initial={{ opacity: 0, y: -4 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, y: -4 }}
                          className="absolute top-full left-0 right-0 mt-1 bg-slate-800 border border-slate-700 rounded-xl shadow-xl z-10 overflow-hidden max-h-40 overflow-y-auto"
                        >
                          {filteredContacts.length > 0 ? (
                            filteredContacts.map((c) => (
                              <button
                                key={c.id}
                                type="button"
                                onClick={() => {
                                  setValue("contact_id", c.id);
                                  setValue("contact_name", c.full_name);
                                  setContactSearch(c.full_name);
                                  setShowContactDropdown(false);
                                }}
                                className="w-full flex items-center gap-3 px-4 py-2.5 hover:bg-slate-700/60 transition-colors text-left"
                              >
                                <ContactAvatar name={c.full_name} size="sm" />
                                <div>
                                  <p className="text-sm text-white">
                                    {c.full_name}
                                  </p>
                                  {c.phone_whatsapp && (
                                    <p className="text-xs text-slate-400">
                                      {c.phone_whatsapp}
                                    </p>
                                  )}
                                </div>
                              </button>
                            ))
                          ) : (
                            <div className="px-4 py-3 text-sm text-slate-400">
                              Sin resultados
                            </div>
                          )}
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                  {errors.contact_id && (
                    <p className="text-xs text-red-400 mt-1">
                      {errors.contact_id.message}
                    </p>
                  )}
                  <input type="hidden" {...register("contact_id")} />
                  <input type="hidden" {...register("contact_name")} />
                </div>

                {/* Title */}
                <div>
                  <label className="text-xs font-medium text-slate-400 block mb-1.5">
                    Título del deal
                  </label>
                  <input
                    {...register("title")}
                    placeholder={`Ej: ${cfg.dealLabel} – ${watchedContactName || "Nombre Apellido"}`}
                    className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm placeholder-slate-500 outline-none transition-colors"
                  />
                  {errors.title && (
                    <p className="text-xs text-red-400 mt-1">
                      {errors.title.message}
                    </p>
                  )}
                </div>

                {/* Stage */}
                <div>
                  <label className="text-xs font-medium text-slate-400 block mb-1.5">
                    Etapa inicial
                  </label>
                  <select
                    {...register("stage")}
                    className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm outline-none transition-colors appearance-none"
                  >
                    <option value="">Seleccioná una etapa</option>
                    {stageNames.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  {errors.stage && (
                    <p className="text-xs text-red-400 mt-1">
                      {errors.stage.message}
                    </p>
                  )}
                </div>

                {/* Value + Currency */}
                <div className="flex gap-3">
                  <div className="flex-1">
                    <label className="text-xs font-medium text-slate-400 block mb-1.5">
                      Valor
                    </label>
                    <div className="relative">
                      <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none" />
                      <input
                        {...register("value")}
                        type="number"
                        placeholder="0"
                        className="w-full pl-9 pr-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm placeholder-slate-500 outline-none transition-colors"
                      />
                    </div>
                    {errors.value && (
                      <p className="text-xs text-red-400 mt-1">
                        {errors.value.message}
                      </p>
                    )}
                  </div>
                  <div className="w-28">
                    <label className="text-xs font-medium text-slate-400 block mb-1.5">
                      Moneda
                    </label>
                    <select
                      {...register("currency")}
                      className="w-full px-3 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm outline-none transition-colors appearance-none"
                    >
                      <option value="PYG">PYG</option>
                      <option value="USD">USD</option>
                      <option value="ARS">ARS</option>
                    </select>
                  </div>
                </div>

                {/* Start date */}
                <div>
                  <label className="text-xs font-medium text-slate-400 block mb-1.5">
                    Fecha de inicio
                  </label>
                  <div className="relative">
                    <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none" />
                    <input
                      {...register("start_date")}
                      type="date"
                      className="w-full pl-9 pr-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm outline-none transition-colors [color-scheme:dark]"
                    />
                  </div>
                </div>
              </form>

              {/* Footer */}
              <div className="px-6 py-4 border-t border-slate-700/50 flex gap-3 flex-shrink-0">
                <button
                  type="button"
                  onClick={() => {
                    reset();
                    setContactSearch("");
                    setSheetOpen(false);
                  }}
                  className="flex-1 py-2.5 rounded-xl text-sm font-medium text-slate-400 hover:text-white bg-slate-800 hover:bg-slate-700 border border-slate-700 transition-colors"
                >
                  Cancelar
                </button>
                <motion.button
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.99 }}
                  type="button"
                  onClick={handleSubmit(onSubmit)}
                  disabled={createDealMutation.isPending}
                  className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-white transition-all disabled:opacity-60"
                  style={{ backgroundColor: cfg.colorHex }}
                >
                  {createDealMutation.isPending ? "Guardando..." : "Crear deal"}
                </motion.button>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
