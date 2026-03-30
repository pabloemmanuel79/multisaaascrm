"use client";

import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { toast } from "sonner";
import {
  X,
  Settings,
  Play,
  Send,
  ChevronDown,
  Bot,
  Thermometer,
  Cpu,
  Zap,
  Clock,
  MessageCircle,
  CheckCircle2,
  Wrench,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { useAgents, useUpdateAgent, useTestAgent } from "@/lib/hooks/use-agents";
import type { AgentConfig, Industry } from "@/types";

// ─── Types ────────────────────────────────────────────────────────────────────

interface AgentMetrics {
  name: string;
  conversations: number;
  resolution_rate: number;
  avg_response_ms: number;
  description: string;
  icon: string;
  tools: string[];
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  latency_ms?: number;
}

// ─── Static Metrics ───────────────────────────────────────────────────────────

const AGENT_METRICS: AgentMetrics[] = [
  // Healthcare
  {
    name: "HealthcareAgent",
    conversations: 247,
    resolution_rate: 84,
    avg_response_ms: 1200,
    description: "Atiende consultas médicas, toma turnos y hace seguimiento de pacientes",
    icon: "🏥",
    tools: ["whatsapp", "calendar", "medical_records"],
  },
  {
    name: "AppointmentAgent",
    conversations: 189,
    resolution_rate: 92,
    avg_response_ms: 800,
    description: "Gestiona agenda, confirma turnos y envía recordatorios automáticos",
    icon: "📅",
    tools: ["calendar", "whatsapp", "notifications"],
  },
  {
    name: "FollowUpAgent",
    conversations: 98,
    resolution_rate: 76,
    avg_response_ms: 2100,
    description: "Hace seguimiento post-consulta y evalúa satisfacción del paciente",
    icon: "📊",
    tools: ["whatsapp", "surveys", "reports"],
  },
  // Insurance
  {
    name: "InsuranceAgent",
    conversations: 312,
    resolution_rate: 88,
    avg_response_ms: 1050,
    description: "Asesora sobre pólizas, coberturas y condiciones del seguro contratado",
    icon: "🛡️",
    tools: ["whatsapp", "crm", "policy_db"],
  },
  {
    name: "QuoteAgent",
    conversations: 201,
    resolution_rate: 79,
    avg_response_ms: 1400,
    description: "Genera cotizaciones personalizadas y compara planes en tiempo real",
    icon: "💼",
    tools: ["calculator", "whatsapp", "email"],
  },
  {
    name: "RenewalAgent",
    conversations: 134,
    resolution_rate: 91,
    avg_response_ms: 950,
    description: "Gestiona renovaciones, recuerda vencimientos y procesa actualizaciones",
    icon: "🔄",
    tools: ["calendar", "whatsapp", "notifications", "crm"],
  },
  // Real estate
  {
    name: "RealEstateAgent",
    conversations: 278,
    resolution_rate: 82,
    avg_response_ms: 1300,
    description: "Presenta propiedades, filtra por preferencias y agenda visitas",
    icon: "🏠",
    tools: ["property_db", "whatsapp", "calendar"],
  },
  {
    name: "PropertyAgent",
    conversations: 156,
    resolution_rate: 87,
    avg_response_ms: 1100,
    description: "Gestiona listado de propiedades, fotos y descripción actualizada",
    icon: "🏗️",
    tools: ["property_db", "media", "crm"],
  },
  {
    name: "VisitAgent",
    conversations: 89,
    resolution_rate: 94,
    avg_response_ms: 720,
    description: "Coordina visitas, confirma disponibilidad y envía direcciones",
    icon: "📍",
    tools: ["calendar", "whatsapp", "maps"],
  },
  // Education
  {
    name: "EducationAgent",
    conversations: 341,
    resolution_rate: 86,
    avg_response_ms: 1150,
    description: "Informa sobre programas académicos, requisitos e inscripciones",
    icon: "🎓",
    tools: ["academic_db", "whatsapp", "email"],
  },
  {
    name: "EnrollmentAgent",
    conversations: 223,
    resolution_rate: 90,
    avg_response_ms: 880,
    description: "Guía el proceso de matrícula, documentación y pagos requeridos",
    icon: "📝",
    tools: ["enrollment_db", "payment", "whatsapp"],
  },
  {
    name: "AdmissionAgent",
    conversations: 167,
    resolution_rate: 78,
    avg_response_ms: 1650,
    description: "Evalúa candidatos, comunica resultados y gestiona el proceso de admisión",
    icon: "🎯",
    tools: ["admission_db", "email", "whatsapp", "scoring"],
  },
];

// ─── Helper: Toggle Switch ────────────────────────────────────────────────────

function ToggleSwitch({
  enabled,
  onChange,
  colorHex,
}: {
  enabled: boolean;
  onChange: (v: boolean) => void;
  colorHex: string;
}) {
  return (
    <button
      onClick={() => onChange(!enabled)}
      className="relative w-11 h-6 rounded-full transition-colors duration-300 flex-shrink-0"
      style={{ backgroundColor: enabled ? colorHex : "#334155" }}
    >
      <motion.div
        className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow-md"
        animate={{ left: enabled ? "calc(100% - 22px)" : "2px" }}
        transition={{ type: "spring", stiffness: 500, damping: 35 }}
      />
    </button>
  );
}

// ─── Helper: Skeleton Card ────────────────────────────────────────────────────

function SkeletonCard() {
  return (
    <div className="bg-slate-800/60 rounded-2xl p-6 border border-slate-700/50 animate-pulse">
      <div className="flex justify-between items-start mb-4">
        <div className="w-16 h-16 bg-slate-700 rounded-2xl" />
        <div className="w-11 h-6 bg-slate-700 rounded-full" />
      </div>
      <div className="h-5 bg-slate-700 rounded-lg w-3/4 mb-2" />
      <div className="h-4 bg-slate-700 rounded-lg w-full mb-1" />
      <div className="h-4 bg-slate-700 rounded-lg w-2/3 mb-4" />
      <div className="h-px bg-slate-700 mb-4" />
      <div className="grid grid-cols-3 gap-2 mb-4">
        {[0, 1, 2].map((i) => <div key={i} className="h-10 bg-slate-700 rounded-lg" />)}
      </div>
      <div className="flex gap-2">
        <div className="h-9 bg-slate-700 rounded-xl flex-1" />
        <div className="h-9 bg-slate-700 rounded-xl flex-1" />
      </div>
    </div>
  );
}

// ─── Config Sheet ─────────────────────────────────────────────────────────────

function ConfigSheet({
  agent,
  metrics,
  colorHex,
  isSaving,
  onClose,
  onSave,
}: {
  agent: AgentConfig | null;
  metrics: AgentMetrics | null;
  colorHex: string;
  isSaving: boolean;
  onClose: () => void;
  onSave: (agentName: string, config: Partial<AgentConfig>) => void;
}) {
  const [form, setForm] = useState<AgentConfig | null>(null);
  const [tone, setTone] = useState<"formal" | "semiformal" | "amigable">("semiformal");

  useEffect(() => {
    if (agent) setForm({ ...agent });
  }, [agent]);

  if (!form || !metrics) return null;

  const charCount = form.system_prompt.length;

  const handleSave = () => {
    onSave(form.name, {
      model: form.model,
      temperature: form.temperature,
      system_prompt: form.system_prompt,
      tools: form.tools,
    });
  };

  return (
    <AnimatePresence>
      {agent && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
          />
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 300, damping: 35 }}
            className="fixed right-0 top-0 h-full w-full max-w-[520px] bg-slate-900 border-l border-slate-700/50 z-50 flex flex-col shadow-2xl"
          >
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-5 border-b border-slate-700/50">
              <div className="flex items-center gap-3">
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center text-xl"
                  style={{ backgroundColor: `${colorHex}20` }}
                >
                  {metrics.icon}
                </div>
                <div>
                  <h2 className="text-white font-bold">{form.name}</h2>
                  <p className="text-slate-400 text-xs">Configuración del agente</p>
                </div>
              </div>
              <button
                onClick={onClose}
                className="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Scrollable body */}
            <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
              {/* Display name */}
              <div className="space-y-2">
                <label className="text-slate-300 text-sm font-medium">Nombre del agente</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm transition-colors"
                  onFocus={(e) => (e.target.style.borderColor = colorHex)}
                  onBlur={(e) => (e.target.style.borderColor = "")}
                />
              </div>

              {/* Tone */}
              <div className="space-y-2">
                <label className="text-slate-300 text-sm font-medium">Tono de comunicación</label>
                <div className="flex gap-2">
                  {(["formal", "semiformal", "amigable"] as const).map((t) => (
                    <button
                      key={t}
                      onClick={() => setTone(t)}
                      className="flex-1 py-2 rounded-xl text-sm font-medium transition-all border"
                      style={
                        tone === t
                          ? { backgroundColor: `${colorHex}20`, borderColor: colorHex, color: colorHex }
                          : { borderColor: "#334155", color: "#94a3b8", backgroundColor: "transparent" }
                      }
                    >
                      {t === "semiformal" ? "Semi-formal" : t.charAt(0).toUpperCase() + t.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {/* System prompt */}
              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <label className="text-slate-300 text-sm font-medium">Instrucciones adicionales</label>
                  <span className="text-xs" style={{ color: charCount > 450 ? "#F59E0B" : "#64748b" }}>
                    {charCount}/500
                  </span>
                </div>
                <textarea
                  rows={6}
                  maxLength={500}
                  value={form.system_prompt}
                  onChange={(e) => setForm({ ...form, system_prompt: e.target.value })}
                  className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm resize-none transition-colors leading-relaxed"
                  onFocus={(e) => (e.target.style.borderColor = colorHex)}
                  onBlur={(e) => (e.target.style.borderColor = "")}
                  placeholder="Instrucciones del sistema para el agente..."
                />
              </div>

              {/* Model */}
              <div className="space-y-2">
                <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                  <Cpu className="w-4 h-4" style={{ color: colorHex }} />
                  Modelo de IA
                </label>
                <div className="relative">
                  <select
                    value={form.model}
                    onChange={(e) => setForm({ ...form, model: e.target.value })}
                    className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 w-full text-sm appearance-none cursor-pointer"
                  >
                    <option value="claude-sonnet-4-5-20251001">Claude Sonnet 4.5 (Recomendado)</option>
                    <option value="claude-haiku-4-5">Claude Haiku 4.5 (Rápido)</option>
                    <option value="claude-opus-4-5">Claude Opus 4.5 (Máxima capacidad)</option>
                  </select>
                  <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none" />
                </div>
              </div>

              {/* Temperature */}
              <div className="space-y-3">
                <label className="text-slate-300 text-sm font-medium flex items-center justify-between">
                  <span className="flex items-center gap-2">
                    <Thermometer className="w-4 h-4" style={{ color: colorHex }} />
                    Temperatura
                  </span>
                  <span className="font-mono text-sm font-bold" style={{ color: colorHex }}>
                    {form.temperature.toFixed(1)}
                  </span>
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  value={form.temperature}
                  onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
                  className="w-full h-2 rounded-full appearance-none cursor-pointer"
                  style={{
                    background: `linear-gradient(to right, ${colorHex} 0%, ${colorHex} ${form.temperature * 100}%, #334155 ${form.temperature * 100}%, #334155 100%)`,
                  }}
                />
                <div className="flex justify-between text-xs text-slate-500">
                  <span>Preciso (0.0)</span>
                  <span>Creativo (1.0)</span>
                </div>
              </div>

              {/* Tools */}
              <div className="space-y-3">
                <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                  <Wrench className="w-4 h-4" style={{ color: colorHex }} />
                  Herramientas habilitadas
                </label>
                <div className="space-y-2">
                  {metrics.tools.map((tool) => {
                    const active = form.tools.includes(tool);
                    return (
                      <div
                        key={tool}
                        className="flex items-center justify-between px-3 py-2 bg-slate-800 rounded-xl border border-slate-700/50"
                      >
                        <span className="text-sm text-slate-300 font-mono">{tool}</span>
                        <ToggleSwitch
                          enabled={active}
                          colorHex={colorHex}
                          onChange={(v) => {
                            setForm({
                              ...form,
                              tools: v
                                ? [...form.tools, tool]
                                : form.tools.filter((t) => t !== tool),
                            });
                          }}
                        />
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Footer */}
            <div className="px-6 py-4 border-t border-slate-700/50 flex gap-3">
              <button
                onClick={onClose}
                disabled={isSaving}
                className="flex-1 py-2.5 rounded-xl border border-slate-700 text-slate-300 hover:text-white hover:border-slate-600 text-sm font-medium transition-colors disabled:opacity-50"
              >
                Cancelar
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="flex-1 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity flex items-center justify-center gap-2 disabled:opacity-60"
                style={{ backgroundColor: colorHex }}
              >
                {isSaving ? (
                  <>
                    <motion.div
                      className="w-4 h-4 rounded-full border-2 border-white/30 border-t-white"
                      animate={{ rotate: 360 }}
                      transition={{ duration: 0.8, repeat: Infinity, ease: "linear" }}
                    />
                    Guardando…
                  </>
                ) : (
                  "Guardar cambios"
                )}
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

// ─── Typing Indicator ─────────────────────────────────────────────────────────

function TypingIndicator({ colorHex }: { colorHex: string }) {
  return (
    <div className="flex items-end gap-2 mb-4">
      <div
        className="w-7 h-7 rounded-xl flex items-center justify-center text-sm flex-shrink-0"
        style={{ backgroundColor: `${colorHex}20` }}
      >
        <Bot className="w-4 h-4" style={{ color: colorHex }} />
      </div>
      <div
        className="px-4 py-3 rounded-2xl rounded-bl-md flex items-center gap-1.5"
        style={{ backgroundColor: `${colorHex}18` }}
      >
        {[0, 1, 2].map((i) => (
          <motion.div
            key={i}
            className="w-2 h-2 rounded-full"
            style={{ backgroundColor: colorHex }}
            animate={{ y: [0, -6, 0] }}
            transition={{ duration: 0.6, repeat: Infinity, delay: i * 0.15 }}
          />
        ))}
      </div>
    </div>
  );
}

// ─── Test Modal ───────────────────────────────────────────────────────────────

function TestModal({
  agent,
  metrics,
  colorHex,
  messages,
  testInput,
  isPending,
  onClose,
  onSend,
  onInputChange,
}: {
  agent: AgentConfig | null;
  metrics: AgentMetrics | null;
  colorHex: string;
  messages: ChatMessage[];
  testInput: string;
  isPending: boolean;
  onClose: () => void;
  onSend: () => void;
  onInputChange: (value: string) => void;
}) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isPending]);

  if (!agent || !metrics) return null;

  const modelLabel = agent.model.includes("haiku")
    ? "Claude Haiku"
    : agent.model.includes("opus")
    ? "Claude Opus"
    : "Claude Sonnet";

  const quickPrompts = ["¿Qué podés hacer?", "Necesito ayuda urgente", "Quiero más información"];

  return (
    <AnimatePresence>
      {agent && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/70 backdrop-blur-md z-50"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.92, y: 30 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.92, y: 30 }}
            transition={{ type: "spring", stiffness: 380, damping: 30 }}
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-[600px]"
            style={{ height: "70vh", maxHeight: "680px" }}
          >
            {/* Ambient glow */}
            <div
              className="absolute inset-0 rounded-2xl opacity-20 blur-2xl -z-10 scale-110"
              style={{ backgroundColor: colorHex }}
            />

            <div className="flex flex-col h-full rounded-2xl border border-slate-700/50 overflow-hidden bg-[#0D1424]">
              {/* Header */}
              <div
                className="px-5 py-4 border-b border-slate-700/50 flex items-center justify-between flex-shrink-0"
                style={{ background: `linear-gradient(135deg, ${colorHex}18 0%, transparent 100%)` }}
              >
                <div className="flex items-center gap-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center text-xl shadow-lg"
                    style={{ backgroundColor: `${colorHex}25`, boxShadow: `0 0 20px ${colorHex}30` }}
                  >
                    {metrics.icon}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-white font-bold text-sm">Probar {agent.name}</h3>
                      <span
                        className="px-2 py-0.5 rounded-full text-xs font-medium"
                        style={{ backgroundColor: `${colorHex}25`, color: colorHex }}
                      >
                        {modelLabel}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 mt-0.5">
                      <motion.div
                        className="w-1.5 h-1.5 rounded-full bg-emerald-400"
                        animate={{ opacity: [1, 0.3, 1] }}
                        transition={{ duration: 2, repeat: Infinity }}
                      />
                      <span className="text-slate-400 text-xs">En línea · Temp {agent.temperature}</span>
                    </div>
                  </div>
                </div>
                <button
                  onClick={onClose}
                  className="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Chat area */}
              <div className="flex-1 overflow-y-auto px-5 py-5">
                <AnimatePresence initial={false}>
                  {messages.map((msg, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, y: 12, scale: 0.95 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      transition={{ duration: 0.25 }}
                      className={`flex gap-2 mb-4 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                    >
                      {msg.role === "assistant" && (
                        <div
                          className="w-7 h-7 rounded-xl flex items-center justify-center text-sm flex-shrink-0 mt-0.5"
                          style={{ backgroundColor: `${colorHex}20` }}
                        >
                          <Bot className="w-4 h-4" style={{ color: colorHex }} />
                        </div>
                      )}
                      <div className={`max-w-[78%] flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}>
                        <div
                          className={`px-4 py-2.5 rounded-2xl text-sm leading-relaxed ${
                            msg.role === "user"
                              ? "bg-slate-700 text-white rounded-br-md"
                              : "text-slate-100 rounded-bl-md"
                          }`}
                          style={
                            msg.role === "assistant"
                              ? { backgroundColor: `${colorHex}18`, border: `1px solid ${colorHex}25` }
                              : {}
                          }
                        >
                          {msg.content}
                        </div>
                        <div className="flex items-center gap-2 mt-1 px-1">
                          <span className="text-slate-600 text-xs">
                            {msg.timestamp.toLocaleTimeString("es-PY", { hour: "2-digit", minute: "2-digit" })}
                          </span>
                          {msg.latency_ms !== undefined && (
                            <span className="text-xs flex items-center gap-1 font-medium" style={{ color: colorHex }}>
                              <Zap className="w-3 h-3" />
                              {(msg.latency_ms / 1000).toFixed(1)}s
                            </span>
                          )}
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>

                {isPending && <TypingIndicator colorHex={colorHex} />}
                <div ref={bottomRef} />
              </div>

              {/* Quick prompts — only shown on first message */}
              {messages.length === 1 && (
                <div className="px-5 pb-3 flex gap-2 flex-wrap flex-shrink-0">
                  {quickPrompts.map((prompt) => (
                    <button
                      key={prompt}
                      onClick={() => {
                        onInputChange(prompt);
                        setTimeout(() => inputRef.current?.focus(), 0);
                      }}
                      className="px-3 py-1.5 rounded-xl text-xs border transition-all hover:opacity-80"
                      style={{ borderColor: `${colorHex}40`, color: colorHex, backgroundColor: `${colorHex}10` }}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              )}

              {/* Input */}
              <div className="px-4 pb-4 flex-shrink-0">
                <div className="flex gap-2 bg-slate-800 rounded-xl border border-slate-700/50 p-1.5">
                  <input
                    ref={inputRef}
                    type="text"
                    value={testInput}
                    onChange={(e) => onInputChange(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && onSend()}
                    placeholder={`Enviar mensaje a ${agent.name}...`}
                    className="flex-1 bg-transparent text-white text-sm placeholder-slate-500 focus:outline-none px-2"
                    disabled={isPending}
                  />
                  <button
                    onClick={onSend}
                    disabled={!testInput.trim() || isPending}
                    className="w-8 h-8 rounded-lg flex items-center justify-center transition-all disabled:opacity-40 disabled:cursor-not-allowed hover:opacity-80"
                    style={{ backgroundColor: colorHex }}
                  >
                    <Send className="w-4 h-4 text-white" />
                  </button>
                </div>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

// ─── Agent Card ───────────────────────────────────────────────────────────────

function AgentCard({
  config,
  metrics,
  colorHex,
  onToggle,
  onConfig,
  onTest,
  index,
}: {
  config: AgentConfig;
  metrics: AgentMetrics;
  colorHex: string;
  onToggle: (name: string, enabled: boolean) => void;
  onConfig: () => void;
  onTest: () => void;
  index: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.1 }}
      className="bg-slate-800/60 rounded-2xl p-6 border border-slate-700/50 flex flex-col gap-4 hover:border-slate-600/70 transition-colors"
    >
      {/* Row 1: Icon + Toggle */}
      <div className="flex items-start justify-between">
        <div
          className="w-16 h-16 rounded-2xl flex items-center justify-center text-3xl shadow-lg"
          style={{ backgroundColor: `${colorHex}15`, boxShadow: `0 4px 24px ${colorHex}20` }}
        >
          {metrics.icon}
        </div>
        <div className="flex items-center gap-2 mt-1">
          <span className="text-xs text-slate-500">{config.enabled ? "Activo" : "Inactivo"}</span>
          <ToggleSwitch
            enabled={config.enabled}
            colorHex={colorHex}
            onChange={(v) => onToggle(config.name, v)}
          />
        </div>
      </div>

      {/* Name + description */}
      <div>
        <h3 className="font-bold text-white text-lg leading-tight">{config.name}</h3>
        <p className="text-sm text-slate-400 mt-1 min-h-[40px] leading-relaxed">{metrics.description}</p>
      </div>

      {/* Divider */}
      <div className="h-px bg-slate-700/60" />

      {/* Metrics */}
      <div className="grid grid-cols-3 gap-2 text-center">
        <div>
          <div className="flex items-center justify-center gap-1 mb-0.5">
            <MessageCircle className="w-3.5 h-3.5" style={{ color: colorHex }} />
            <span className="font-bold text-white text-sm">{metrics.conversations}</span>
          </div>
          <span className="text-slate-500 text-xs">conversaciones</span>
        </div>
        <div>
          <div className="flex items-center justify-center gap-1 mb-0.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span className="font-bold text-white text-sm">{metrics.resolution_rate}%</span>
          </div>
          <span className="text-slate-500 text-xs">resolución</span>
        </div>
        <div>
          <div className="flex items-center justify-center gap-1 mb-0.5">
            <Clock className="w-3.5 h-3.5 text-amber-400" />
            <span className="font-bold text-white text-sm">{metrics.avg_response_ms}ms</span>
          </div>
          <span className="text-slate-500 text-xs">resp. promedio</span>
        </div>
      </div>

      {/* Tools */}
      <div className="flex flex-wrap gap-1.5">
        {metrics.tools.map((tool) => (
          <span
            key={tool}
            className="px-2 py-0.5 bg-slate-700/80 text-slate-300 text-xs rounded-lg border border-slate-600/50 font-mono"
          >
            {tool}
          </span>
        ))}
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={onConfig}
          className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-xl border border-slate-700 text-slate-300 hover:text-white hover:border-slate-600 text-sm font-medium transition-colors"
        >
          <Settings className="w-4 h-4" />
          Configurar
        </button>
        <button
          onClick={onTest}
          className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity"
          style={{ backgroundColor: colorHex }}
        >
          <Play className="w-4 h-4 fill-white" />
          Probar
        </button>
      </div>
    </motion.div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function AgentsPage() {
  const { tenant } = useAuthStore();
  const industry = (tenant?.industry ?? "healthcare") as Industry;
  const cfg = INDUSTRY_CONFIG[industry];
  const colorHex = tenant?.primary_color ?? cfg.colorHex;

  // ── Real API hooks ──────────────────────────────────────────────────────────
  const { data: agents = [], isLoading } = useAgents();
  const updateAgent = useUpdateAgent();
  const testAgentMutation = useTestAgent();

  // ── UI state ────────────────────────────────────────────────────────────────
  const [editingAgent, setEditingAgent] = useState<string | null>(null);
  const [testingAgentName, setTestingAgentName] = useState<string | null>(null);
  const [testMessages, setTestMessages] = useState<ChatMessage[]>([]);
  const [testInput, setTestInput] = useState("");

  // Derived
  const industryAgentNames = cfg.agents;
  const activeConfigs = agents.filter((c) => industryAgentNames.includes(c.name));
  const activeMetrics = AGENT_METRICS.filter((m) => industryAgentNames.includes(m.name));
  const enabledCount = activeConfigs.filter((c) => c.enabled).length;

  const configAgent = editingAgent ? (activeConfigs.find((c) => c.name === editingAgent) ?? null) : null;
  const testingAgent = testingAgentName ? (activeConfigs.find((c) => c.name === testingAgentName) ?? null) : null;

  // ── Handlers ────────────────────────────────────────────────────────────────

  const handleToggle = (agentName: string, currentEnabled: boolean) => {
    updateAgent.mutate({ name: agentName, payload: { enabled: !currentEnabled } });
  };

  const handleSaveConfig = (agentName: string, config: Partial<AgentConfig>) => {
    updateAgent.mutate({ name: agentName, payload: config }, {
      onSuccess: () => setEditingAgent(null),
    });
  };

  const handleOpenTest = (agentName: string, agentDescription: string) => {
    const agentConfig = activeConfigs.find((c) => c.name === agentName);
    if (!agentConfig) return;
    setTestMessages([
      {
        role: "assistant",
        content: `¡Hola! Soy ${agentName}. ${
          agentDescription.charAt(0).toUpperCase() + agentDescription.slice(1)
        }. ¿En qué puedo ayudarte hoy?`,
        timestamp: new Date(),
      },
    ]);
    setTestInput("");
    setTestingAgentName(agentName);
  };

  const handleTestSend = () => {
    if (!testInput.trim() || !testingAgent) return;
    const userMsg = testInput;
    setTestInput("");
    setTestMessages((prev) => [...prev, { role: "user", content: userMsg, timestamp: new Date() }]);

    testAgentMutation.mutate(
      { agent_name: testingAgent.name, message: userMsg },
      {
        onSuccess: (response) => {
          setTestMessages((prev) => [
            ...prev,
            {
              role: "assistant",
              content: response.response,
              timestamp: new Date(),
              latency_ms: response.latency_ms,
            },
          ]);
        },
      }
    );
  };

  const handleCloseTest = () => {
    setTestingAgentName(null);
    setTestMessages([]);
    setTestInput("");
  };

  // ── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="min-h-screen p-6 lg:p-8" style={{ background: "#0F172A" }}>
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="mb-8"
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-white tracking-tight">Agentes IA</h1>
            <p className="text-slate-400 mt-1">
              <span style={{ color: colorHex }} className="font-medium">
                {enabledCount}
              </span>{" "}
              {enabledCount === 1 ? "agente activo" : "agentes activos"} ·{" "}
              <span className="text-slate-500">Industria: {cfg.name}</span>
            </p>
          </div>
          <div
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border text-sm font-medium self-start sm:self-auto"
            style={{ backgroundColor: `${colorHex}12`, borderColor: `${colorHex}30`, color: colorHex }}
          >
            <Cpu className="w-4 h-4" />
            Claude Sonnet 4.5
          </div>
        </div>
      </motion.div>

      {/* Cards grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {[0, 1, 2].map((i) => <SkeletonCard key={i} />)}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {activeConfigs.map((config, i) => {
            const metrics = activeMetrics.find((m) => m.name === config.name);
            if (!metrics) return null;
            return (
              <AgentCard
                key={config.name}
                config={config}
                metrics={metrics}
                colorHex={colorHex}
                onToggle={handleToggle}
                onConfig={() => setEditingAgent(config.name)}
                onTest={() => handleOpenTest(config.name, metrics.description)}
                index={i}
              />
            );
          })}
        </div>
      )}

      {/* Config Sheet */}
      <ConfigSheet
        agent={configAgent}
        metrics={configAgent ? (AGENT_METRICS.find((m) => m.name === configAgent.name) ?? null) : null}
        colorHex={colorHex}
        isSaving={updateAgent.isPending}
        onClose={() => setEditingAgent(null)}
        onSave={handleSaveConfig}
      />

      {/* Test Modal */}
      <TestModal
        agent={testingAgent}
        metrics={testingAgent ? (AGENT_METRICS.find((m) => m.name === testingAgent.name) ?? null) : null}
        colorHex={colorHex}
        messages={testMessages}
        testInput={testInput}
        isPending={testAgentMutation.isPending}
        onClose={handleCloseTest}
        onSend={handleTestSend}
        onInputChange={setTestInput}
      />
    </div>
  );
}
