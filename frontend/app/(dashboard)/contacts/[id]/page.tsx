"use client";

import { useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { toast } from "sonner";
import { format, formatDistanceToNow } from "date-fns";
import { es } from "date-fns/locale";
import * as Tabs from "@radix-ui/react-tabs";
import {
  ArrowLeft,
  Phone,
  Mail,
  CreditCard,
  MapPin,
  Calendar,
  Pencil,
  Plus,
  Upload,
  FileText,
  MessageSquare,
  TrendingUp,
  Users,
  CheckCircle2,
  Activity,
  ChevronDown,
  Send,
  Loader2,
} from "lucide-react";

import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Skeleton } from "@/components/shared/LoadingSkeleton";
import { useContact, useUpdateContact } from "@/lib/hooks/use-contacts";
import type { Contact, Deal, Conversation, ActivityItem, LeadSource } from "@/types";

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
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${cfg.bg} ${cfg.text}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
      {cfg.label}
    </span>
  );
}

// ─── Score bar ───────────────────────────────────────────────────────────────

function ScoreBar({ score, size = "sm" }: { score: number; size?: "sm" | "lg" }) {
  const color =
    score >= 70 ? "#22c55e" :
    score >= 40 ? "#f59e0b" :
    "#ef4444";

  if (size === "lg") {
    return (
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="text-xs text-slate-400">Score IA</span>
          <span className="text-2xl font-bold" style={{ color }}>{score}</span>
        </div>
        <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
          <motion.div
            className="h-full rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${score}%` }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            style={{ backgroundColor: color }}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 min-w-[80px]">
      <div className="flex-1 h-1.5 bg-slate-700 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full"
          style={{ width: `${score}%`, backgroundColor: color }}
        />
      </div>
      <span className="text-xs font-semibold text-slate-300 w-6 text-right">{score}</span>
    </div>
  );
}

// ─── Activity type config ────────────────────────────────────────────────────

const ACTIVITY_CONFIG: Record<string, { icon: React.ReactNode; color: string }> = {
  contact_created:  { icon: <Users size={14} />,        color: "text-blue-400 bg-blue-500/10" },
  deal_updated:     { icon: <TrendingUp size={14} />,   color: "text-amber-400 bg-amber-500/10" },
  message_received: { icon: <MessageSquare size={14} />, color: "text-green-400 bg-green-500/10" },
  deal_won:         { icon: <CheckCircle2 size={14} />, color: "text-emerald-400 bg-emerald-500/10" },
};

// ─── Format currency ─────────────────────────────────────────────────────────

function formatCurrency(value: number, currency: string) {
  if (currency === "PYG") {
    return `Gs. ${value.toLocaleString("es-PY")}`;
  }
  return `${currency} ${value.toLocaleString()}`;
}

// ─── Skeleton ────────────────────────────────────────────────────────────────

function ContactDetailSkeleton() {
  return (
    <div className="flex gap-6 min-h-screen p-6">
      <div className="w-80 flex-shrink-0 space-y-4">
        <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-4">
          <div className="flex justify-center">
            <Skeleton className="w-20 h-20 rounded-full" />
          </div>
          <Skeleton className="h-5 w-3/4 mx-auto" />
          <Skeleton className="h-4 w-1/2 mx-auto" />
          <div className="space-y-3 pt-2">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-4 w-full" />
            ))}
          </div>
        </div>
      </div>
      <div className="flex-1 space-y-4">
        <Skeleton className="h-10 w-80" />
        <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className={`h-16 w-full`} />
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Page ────────────────────────────────────────────────────────────────────

export default function ContactDetailPage({
  params,
}: {
  params: { id: string };
}) {
  const router = useRouter();
  const { tenant, user } = useAuthStore();

  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];

  const { data: contact, isLoading } = useContact(params.id);
  const updateContact = useUpdateContact(params.id);

  const [activeTab, setActiveTab] = useState("timeline");
  const [noteText, setNoteText] = useState("");
  const [addingNote, setAddingNote] = useState(false);
  const [localNotes, setLocalNotes] = useState<Array<{ id: string; author: string; text: string; created_at: string }>>([]);
  const [showMoreTimeline, setShowMoreTimeline] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (isLoading) return <ContactDetailSkeleton />;

  if (!contact) {
    return (
      <div className="min-h-screen bg-[#0F172A] flex items-center justify-center p-6">
        <div className="text-center space-y-4">
          <p className="text-slate-400 text-lg">Contacto no encontrado</p>
          <button
            onClick={() => router.push("/contacts")}
            className="flex items-center gap-2 text-slate-400 hover:text-white text-sm transition mx-auto"
          >
            <ArrowLeft size={16} />
            Volver a {cfg.contactsLabel}
          </button>
        </div>
      </div>
    );
  }

  // Timeline, deals, conversations — use data from contact or empty arrays as fallback
  const timeline: ActivityItem[] = (contact as any).timeline ?? [];
  const deals: Deal[] = (contact as any).deals ?? [];
  const conversations: Conversation[] = (contact as any).conversations ?? [];

  const visibleTimeline = showMoreTimeline ? timeline : timeline.slice(0, 5);

  const activeDeals = deals.filter((d) => d.status === "open").length;
  const wonDeals = deals.filter((d) => d.status === "won").length;

  const handleAddNote = async () => {
    if (!noteText.trim()) return;
    setAddingNote(true);
    const newNote = {
      id: `note-${Date.now()}`,
      author: user?.full_name ?? "Usuario",
      text: noteText.trim(),
      created_at: new Date().toISOString(),
    };
    updateContact.mutate(
      { notes: [...localNotes.map((n) => n.text), newNote.text] } as any,
      {
        onSettled: () => {
          setLocalNotes((prev) => [newNote, ...prev]);
          setNoteText("");
          setAddingNote(false);
          toast.success("Nota agregada");
        },
      }
    );
  };

  const relativeTime = (dateStr: string) =>
    formatDistanceToNow(new Date(dateStr), { addSuffix: true, locale: es });

  const inputCls =
    "w-full bg-slate-800 border border-slate-700 text-white placeholder-slate-500 rounded-xl px-4 py-2.5 text-sm outline-none focus:ring-1 focus:ring-slate-500 transition";

  // Documents — use contact data or empty fallback
  const docs: Array<{ id: string; name: string; size: string; date: string; type: string }> =
    (contact as any).documents ?? [];

  return (
    <div className="min-h-screen bg-[#0F172A] p-6">
      {/* Back button */}
      <button
        onClick={() => router.push("/contacts")}
        className="flex items-center gap-2 text-slate-400 hover:text-white text-sm mb-6 transition"
      >
        <ArrowLeft size={16} />
        Volver a {cfg.contactsLabel}
      </button>

      {/* Layout */}
      <div className="flex gap-6 items-start">
        {/* ─── LEFT COLUMN ─────────────────────────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, x: -16 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.35 }}
          className="w-80 flex-shrink-0 space-y-4"
        >
          <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-5">
            {/* Avatar + name */}
            <div className="flex flex-col items-center text-center gap-3">
              <ContactAvatar
                name={contact.full_name}
                colorHex={cfg.colorHex}
                size="lg"
                className="!w-20 !h-20 !text-2xl"
              />
              <div>
                <h2 className="text-xl font-bold text-white">
                  {contact.full_name}
                </h2>
                <div className="flex flex-wrap items-center justify-center gap-2 mt-2">
                  {contact.city && (
                    <span className="text-xs text-slate-400 bg-slate-700/50 px-2 py-0.5 rounded-full">
                      {contact.city}
                    </span>
                  )}
                  <LeadSourceBadge source={contact.lead_source} />
                </div>
              </div>
            </div>

            {/* Score */}
            <div className="bg-slate-900/50 rounded-xl p-4">
              <ScoreBar score={contact.score} size="lg" />
            </div>

            <div className="border-t border-slate-700/50" />

            {/* Data list */}
            <div className="space-y-3">
              <DataRow icon={<Phone size={14} />}>
                <a
                  href={`https://wa.me/${contact.phone_whatsapp.replace(/\D/g, "")}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-green-400 hover:text-green-300 text-sm transition"
                >
                  {contact.phone_whatsapp}
                </a>
              </DataRow>
              <DataRow icon={<Mail size={14} />}>
                {contact.email ? (
                  <a
                    href={`mailto:${contact.email}`}
                    className="text-blue-400 hover:text-blue-300 text-sm transition"
                  >
                    {contact.email}
                  </a>
                ) : (
                  <span className="text-slate-500 text-sm">Sin email</span>
                )}
              </DataRow>
              <DataRow icon={<CreditCard size={14} />}>
                <span className="text-slate-300 text-sm">
                  {contact.document_number || "—"}
                </span>
              </DataRow>
              <DataRow icon={<MapPin size={14} />}>
                <span className="text-slate-300 text-sm">
                  {contact.city ?? "Sin ciudad"}
                </span>
              </DataRow>
              <DataRow icon={<Calendar size={14} />}>
                <span className="text-slate-300 text-sm">
                  Desde{" "}
                  {format(new Date(contact.created_at), "dd/MM/yyyy")}
                </span>
              </DataRow>
            </div>

            {/* Custom fields */}
            {Object.keys(contact.custom_fields).length > 0 && (
              <>
                <div className="border-t border-slate-700/50" />
                <div className="space-y-2">
                  {Object.entries(contact.custom_fields).map(([k, v]) => (
                    <div key={k} className="flex justify-between items-center">
                      <span className="text-xs text-slate-500 capitalize">
                        {k.replace(/_/g, " ")}
                      </span>
                      <span className="text-xs text-slate-300 font-medium">
                        {String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              </>
            )}

            <div className="border-t border-slate-700/50" />

            {/* Stats grid */}
            <div className="grid grid-cols-2 gap-3">
              <StatCard label="Deals activos" value={activeDeals} color="#3B82F6" icon={<Activity size={14} />} />
              <StatCard label="Deals ganados" value={wonDeals} color="#22c55e" icon={<CheckCircle2 size={14} />} />
              <StatCard label="Conversaciones" value={conversations.length} color="#8B5CF6" icon={<MessageSquare size={14} />} />
              <StatCard label="Score promedio" value={contact.score} color={contact.score >= 70 ? "#22c55e" : "#f59e0b"} icon={<TrendingUp size={14} />} />
            </div>

            <div className="border-t border-slate-700/50" />

            {/* Action buttons */}
            <div className="space-y-2">
              <button
                onClick={() => toast.info("Editar — próximamente")}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-500 hover:text-white text-sm font-medium transition"
              >
                <Pencil size={14} />
                Editar {cfg.contactLabel}
              </button>
              <button
                onClick={() => toast.info("Nueva operación — próximamente")}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-white text-sm font-semibold hover:opacity-90 transition"
                style={{ backgroundColor: cfg.colorHex }}
              >
                <Plus size={14} />
                Nueva {cfg.dealLabel}
              </button>
            </div>
          </div>
        </motion.div>

        {/* ─── RIGHT COLUMN ────────────────────────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, x: 16 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.35 }}
          className="flex-1 min-w-0"
        >
          <Tabs.Root value={activeTab} onValueChange={setActiveTab}>
            {/* Tab list */}
            <Tabs.List className="flex gap-1 bg-slate-800/60 border border-slate-700/50 rounded-2xl p-1.5 mb-5 overflow-x-auto">
              {[
                { value: "timeline",       label: "Timeline",       icon: <Activity size={14} /> },
                { value: "deals",          label: cfg.dealsLabel,   icon: <TrendingUp size={14} /> },
                { value: "conversations",  label: "Conversaciones", icon: <MessageSquare size={14} /> },
                { value: "documents",      label: "Documentos",     icon: <FileText size={14} /> },
                { value: "notes",          label: "Notas",          icon: <Pencil size={14} /> },
              ].map((tab) => (
                <Tabs.Trigger
                  key={tab.value}
                  value={tab.value}
                  className={`flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium transition whitespace-nowrap flex-shrink-0 ${
                    activeTab === tab.value
                      ? "text-white shadow-sm"
                      : "text-slate-400 hover:text-white"
                  }`}
                  style={
                    activeTab === tab.value
                      ? { backgroundColor: cfg.colorHex }
                      : {}
                  }
                >
                  {tab.icon}
                  {tab.label}
                </Tabs.Trigger>
              ))}
            </Tabs.List>

            {/* ── Timeline ── */}
            <Tabs.Content value="timeline">
              <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6">
                <h3 className="text-base font-semibold text-white mb-6">
                  Actividad reciente
                </h3>
                <div className="relative">
                  {/* Vertical line */}
                  <div className="absolute left-4 top-0 bottom-0 w-px bg-slate-700/50" />

                  {timeline.length === 0 ? (
                    <p className="text-slate-500 text-sm text-center py-8">Sin actividad registrada</p>
                  ) : (
                    <div className="space-y-0">
                      {visibleTimeline.map((item, i) => {
                        const actCfg =
                          ACTIVITY_CONFIG[item.type] ?? {
                            icon: <Activity size={14} />,
                            color: "text-slate-400 bg-slate-700",
                          };
                        return (
                          <motion.div
                            key={item.id}
                            initial={{ opacity: 0, x: -8 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: i * 0.05 }}
                            className="relative flex gap-4 pb-6"
                          >
                            {/* Dot */}
                            <div
                              className={`relative z-10 w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${actCfg.color}`}
                            >
                              {actCfg.icon}
                            </div>
                            {/* Content */}
                            <div className="flex-1 pt-1">
                              <p className="text-sm text-slate-200">
                                {item.description}
                              </p>
                              <p className="text-xs text-slate-500 mt-0.5">
                                {relativeTime(item.created_at)}
                              </p>
                            </div>
                          </motion.div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {timeline.length > 5 && (
                  <button
                    onClick={() => setShowMoreTimeline((v) => !v)}
                    className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition mx-auto mt-2"
                  >
                    <ChevronDown
                      size={16}
                      className={`transition-transform ${showMoreTimeline ? "rotate-180" : ""}`}
                    />
                    {showMoreTimeline ? "Ver menos" : `Ver ${timeline.length - 5} más`}
                  </button>
                )}
              </div>
            </Tabs.Content>

            {/* ── Deals ── */}
            <Tabs.Content value="deals">
              <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-semibold text-white">
                    {cfg.dealsLabel}
                  </h3>
                  <button
                    onClick={() => toast.info("Nueva operación — próximamente")}
                    className="flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-xl text-white font-medium hover:opacity-90 transition"
                    style={{ backgroundColor: cfg.colorHex }}
                  >
                    <Plus size={14} />
                    Nueva {cfg.dealLabel}
                  </button>
                </div>

                {deals.length === 0 ? (
                  <p className="text-slate-500 text-sm text-center py-8">Sin operaciones registradas</p>
                ) : (
                  <div className="space-y-3">
                    {deals.map((deal, i) => (
                      <motion.div
                        key={deal.id}
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.06 }}
                        className="bg-slate-900/50 border border-slate-700/40 rounded-xl p-4 space-y-3"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-xs text-slate-500 font-mono mb-0.5">
                              {deal.deal_number}
                            </p>
                            <p className="text-sm font-semibold text-white">
                              {deal.title}
                            </p>
                          </div>
                          <StatusBadge status={deal.status} />
                        </div>

                        <div className="flex items-center justify-between text-sm">
                          <span className="text-slate-400 text-xs bg-slate-800 px-2 py-0.5 rounded-lg">
                            {deal.stage}
                          </span>
                          <span className="font-semibold text-white">
                            {formatCurrency(deal.value, deal.currency)}
                          </span>
                        </div>

                        {/* Probability bar */}
                        <div className="space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="text-xs text-slate-500">
                              Probabilidad
                            </span>
                            <span className="text-xs font-medium text-slate-300">
                              {deal.probability}%
                            </span>
                          </div>
                          <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${deal.probability}%`,
                                backgroundColor: cfg.colorHex,
                              }}
                            />
                          </div>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                )}
              </div>
            </Tabs.Content>

            {/* ── Conversations ── */}
            <Tabs.Content value="conversations">
              <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-4">
                <h3 className="text-base font-semibold text-white">
                  Conversaciones
                </h3>
                {conversations.length === 0 ? (
                  <p className="text-slate-500 text-sm text-center py-8">Sin conversaciones registradas</p>
                ) : (
                  <div className="space-y-3">
                    {conversations.map((conv, i) => (
                      <motion.div
                        key={conv.id}
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.06 }}
                        className="bg-slate-900/50 border border-slate-700/40 rounded-xl p-4"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-2">
                            <div
                              className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-semibold"
                              style={{ backgroundColor: cfg.colorHex + "30", color: cfg.colorHex }}
                            >
                              AI
                            </div>
                            <div>
                              <p className="text-sm font-medium text-white">
                                {conv.current_agent}
                              </p>
                              <p className="text-xs text-slate-500">
                                {relativeTime(conv.last_message_at)}
                              </p>
                            </div>
                          </div>
                          <StatusBadge status={conv.status} />
                        </div>
                        <button
                          onClick={() =>
                            toast.info("Ver conversación — próximamente")
                          }
                          className="w-full py-2 rounded-lg border border-slate-600 text-slate-300 hover:border-slate-500 hover:text-white text-xs font-medium transition"
                        >
                          Ver conversación
                        </button>
                      </motion.div>
                    ))}
                  </div>
                )}
              </div>
            </Tabs.Content>

            {/* ── Documents ── */}
            <Tabs.Content value="documents">
              <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-5">
                <h3 className="text-base font-semibold text-white">
                  Documentos
                </h3>

                {/* Upload zone */}
                <div
                  onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragOver(false);
                    toast.info("Carga de archivos — próximamente");
                  }}
                  onClick={() => fileInputRef.current?.click()}
                  className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition ${
                    dragOver
                      ? "border-slate-400 bg-slate-700/30"
                      : "border-slate-700 hover:border-slate-600 hover:bg-slate-800/30"
                  }`}
                >
                  <input ref={fileInputRef} type="file" multiple className="hidden" />
                  <Upload size={28} className="mx-auto text-slate-500 mb-3" />
                  <p className="text-sm text-slate-400 font-medium">
                    Arrastrá archivos aquí o hacé click para subir
                  </p>
                  <p className="text-xs text-slate-600 mt-1">
                    PDF, JPG, PNG hasta 10 MB
                  </p>
                </div>

                {/* Document list */}
                {docs.length > 0 && (
                  <div className="space-y-2">
                    {docs.map((doc) => (
                      <div
                        key={doc.id}
                        className="flex items-center gap-3 bg-slate-900/50 border border-slate-700/40 rounded-xl px-4 py-3"
                      >
                        <div className="w-9 h-9 bg-red-500/10 rounded-lg flex items-center justify-center flex-shrink-0">
                          <FileText size={16} className="text-red-400" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-white truncate">
                            {doc.name}
                          </p>
                          <p className="text-xs text-slate-500">
                            {doc.size} ·{" "}
                            {format(new Date(doc.date), "dd/MM/yyyy")}
                          </p>
                        </div>
                        <button
                          onClick={() =>
                            toast.info("Descarga — próximamente")
                          }
                          className="text-xs text-slate-400 hover:text-white transition px-2 py-1 rounded-lg hover:bg-slate-700"
                        >
                          Descargar
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </Tabs.Content>

            {/* ── Notes ── */}
            <Tabs.Content value="notes">
              <div className="rounded-2xl border border-slate-700/50 bg-slate-800/60 p-6 space-y-5">
                <h3 className="text-base font-semibold text-white">Notas</h3>

                {/* Add note form */}
                <div className="space-y-2">
                  <textarea
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    placeholder="Escribí una nota sobre este contacto..."
                    rows={3}
                    className={`${inputCls} resize-none`}
                  />
                  <div className="flex justify-end">
                    <button
                      onClick={handleAddNote}
                      disabled={addingNote || !noteText.trim()}
                      className="flex items-center gap-2 px-4 py-2 rounded-xl text-white text-sm font-semibold hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed transition"
                      style={{ backgroundColor: cfg.colorHex }}
                    >
                      {addingNote ? (
                        <Loader2 size={14} className="animate-spin" />
                      ) : (
                        <Send size={14} />
                      )}
                      Agregar nota
                    </button>
                  </div>
                </div>

                {/* Notes list */}
                <div className="space-y-3">
                  <AnimatePresence initial={false}>
                    {localNotes.map((note) => (
                      <motion.div
                        key={note.id}
                        initial={{ opacity: 0, y: -8, scale: 0.98 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: -8 }}
                        transition={{ duration: 0.2 }}
                        className="bg-slate-900/50 border border-slate-700/40 rounded-xl p-4 space-y-2"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <div
                              className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-semibold"
                              style={{
                                backgroundColor: cfg.colorHex + "30",
                                color: cfg.colorHex,
                              }}
                            >
                              {note.author
                                .split(" ")
                                .map((p) => p[0])
                                .join("")
                                .slice(0, 2)
                                .toUpperCase()}
                            </div>
                            <span className="text-xs font-medium text-slate-300">
                              {note.author}
                            </span>
                          </div>
                          <span className="text-xs text-slate-500">
                            {relativeTime(note.created_at)}
                          </span>
                        </div>
                        <p className="text-sm text-slate-300 leading-relaxed">
                          {note.text}
                        </p>
                      </motion.div>
                    ))}
                  </AnimatePresence>
                </div>
              </div>
            </Tabs.Content>
          </Tabs.Root>
        </motion.div>
      </div>
    </div>
  );
}

// ─── Sub-components ──────────────────────────────────────────────────────────

function DataRow({
  icon,
  children,
}: {
  icon: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="flex items-center gap-3">
      <span className="text-slate-500 flex-shrink-0">{icon}</span>
      <div className="flex-1 min-w-0">{children}</div>
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
  icon,
}: {
  label: string;
  value: number;
  color: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="bg-slate-900/50 rounded-xl p-3 space-y-1.5">
      <div
        className="w-6 h-6 rounded-lg flex items-center justify-center"
        style={{ backgroundColor: color + "20", color }}
      >
        {icon}
      </div>
      <p className="text-lg font-bold text-white">{value}</p>
      <p className="text-xs text-slate-500 leading-tight">{label}</p>
    </div>
  );
}
