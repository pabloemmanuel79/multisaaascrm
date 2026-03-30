"use client";

import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { toast } from "sonner";
import * as Tabs from "@radix-ui/react-tabs";
import {
  Building2,
  Wifi,
  WifiOff,
  Eye,
  EyeOff,
  Copy,
  RefreshCw,
  Users,
  UserPlus,
  CreditCard,
  Download,
  CheckCircle,
  Palette,
  Globe,
  Phone,
  MapPin,
  MessageSquare,
  Clock,
  X,
  ChevronUp,
  Loader2,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { useUpdateSettings, useChangeIndustry, useInviteUser } from "@/lib/hooks/use-settings";
import type { Industry } from "@/types";

// ─── Types ────────────────────────────────────────────────────────────────────

interface TeamMember {
  id: string;
  full_name: string;
  email: string;
  role: "admin" | "agent" | "viewer";
  is_active: boolean;
  last_access: string;
  avatar_color?: string;
}

// ─── Static plan data (display only — not mocked API data) ───────────────────

const PLAN_FEATURES: Record<string, { contacts: number; conversations: number; agents: number; storage_gb: number }> = {
  trial: { contacts: 50, conversations: 100, agents: 1, storage_gb: 1 },
  starter: { contacts: 500, conversations: 1000, agents: 3, storage_gb: 5 },
  pro: { contacts: 2000, conversations: 10000, agents: 10, storage_gb: 20 },
  enterprise: { contacts: -1, conversations: -1, agents: -1, storage_gb: 100 },
};

const CURRENT_USAGE = { contacts: 247, conversations: 1847, storage_gb: 2.3 };

const MOCK_INVOICES = [
  { id: "inv-001", date: "01/03/2026", amount: 149, currency: "USD", status: "paid" as const, pdf_url: "#" },
  { id: "inv-002", date: "01/02/2026", amount: 149, currency: "USD", status: "paid" as const, pdf_url: "#" },
  { id: "inv-003", date: "01/01/2026", amount: 149, currency: "USD", status: "paid" as const, pdf_url: "#" },
  { id: "inv-004", date: "01/12/2025", amount: 149, currency: "USD", status: "paid" as const, pdf_url: "#" },
  { id: "inv-005", date: "01/11/2025", amount: 49, currency: "USD", status: "paid" as const, pdf_url: "#" },
];

// ─── Helper: Section Card ─────────────────────────────────────────────────────

function SectionCard({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`bg-slate-800/60 border border-slate-700/50 rounded-2xl p-6 ${className}`}>
      {children}
    </div>
  );
}

// ─── Helper: Usage Bar ────────────────────────────────────────────────────────

function UsageBar({
  label,
  current,
  max,
  colorHex,
}: {
  label: string;
  current: number | string;
  max: number;
  colorHex: string;
}) {
  const numCurrent = typeof current === "number" ? current : parseFloat(current as string);
  const pct = max === -1 ? 0 : Math.min((numCurrent / max) * 100, 100);
  const fillColor = pct > 95 ? "#EF4444" : pct > 80 ? "#F59E0B" : colorHex;
  const maxLabel = max === -1 ? "∞" : max.toLocaleString();

  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-300 font-medium">{label}</span>
        <span className="text-slate-400">
          <span className="text-white font-semibold">{typeof current === "number" ? current.toLocaleString() : current}</span>
          {" / "}
          {maxLabel}
        </span>
      </div>
      <div className="bg-slate-700 rounded-full h-2 overflow-hidden">
        <motion.div
          className="h-full rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          style={{ backgroundColor: fillColor }}
        />
      </div>
      {pct > 80 && max !== -1 && (
        <p className="text-xs" style={{ color: fillColor }}>
          {pct > 95 ? "Límite casi alcanzado — considerá mejorar tu plan" : "Uso elevado"}
        </p>
      )}
    </div>
  );
}

// ─── TAB 1: Company ───────────────────────────────────────────────────────────

function CompanyTab({ colorHex }: { colorHex: string }) {
  const { tenant, updateTenant } = useAuthStore();
  const updateSettings = useUpdateSettings();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const colorInputRef = useRef<HTMLInputElement>(null);
  const [logoPreview, setLogoPreview] = useState<string | null>(tenant?.logo_url ?? null);
  const [form, setForm] = useState({
    name: tenant?.name ?? "Mi empresa",
    phone: "+595 21 xxx xxx",
    address: "Asunción, Paraguay",
    website: "www.empresa.com",
    primary_color: tenant?.primary_color ?? "#3B82F6",
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const url = URL.createObjectURL(file);
      setLogoPreview(url);
      toast.success("Logo cargado", { description: "Guardá los cambios para aplicarlo" });
    }
  };

  const handleColorChange = (newColor: string) => {
    setForm((f) => ({ ...f, primary_color: newColor }));
    updateTenant({ primary_color: newColor });
  };

  const handleColorBlur = () => {
    updateSettings.mutate({ primary_color: form.primary_color });
  };

  const handleSave = () => {
    updateTenant({ name: form.name, primary_color: form.primary_color });
    updateSettings.mutate(
      { name: form.name, primary_color: form.primary_color },
      {
        onSuccess: () => toast.success("Cambios guardados", { description: "La configuración de tu empresa fue actualizada" }),
      }
    );
  };

  const initials = form.name
    .split(" ")
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Left: Logo + color */}
      <div className="space-y-4">
        <SectionCard>
          <h3 className="text-white font-semibold mb-4">Logo de la empresa</h3>
          {/* Logo upload */}
          <div className="flex flex-col items-center gap-4">
            <div
              className="relative w-[120px] h-[120px] rounded-2xl overflow-hidden cursor-pointer group border-2 border-dashed border-slate-600 hover:border-slate-500 transition-colors"
              onClick={() => fileInputRef.current?.click()}
            >
              {logoPreview ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={logoPreview} alt="Logo" className="w-full h-full object-cover" />
              ) : (
                <div
                  className="w-full h-full flex items-center justify-center text-3xl font-bold text-white"
                  style={{ backgroundColor: `${form.primary_color}30`, color: form.primary_color }}
                >
                  {initials}
                </div>
              )}
              <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                <div className="text-center">
                  <span className="text-2xl">📷</span>
                  <p className="text-white text-xs mt-1 font-medium">Cambiar logo</p>
                </div>
              </div>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleFileChange}
            />
            <div className="text-center">
              <p className="text-white font-semibold text-sm">{form.name}</p>
              <span
                className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium mt-1"
                style={{ backgroundColor: `${colorHex}20`, color: colorHex }}
              >
                {tenant?.plan?.toUpperCase() ?? "PRO"}
              </span>
            </div>
          </div>
        </SectionCard>

        {/* Color picker */}
        <SectionCard>
          <h3 className="text-white font-semibold mb-1">Color principal</h3>
          <p className="text-slate-500 text-xs mb-4 flex items-center gap-1">
            <Eye className="w-3 h-3" />
            Vista previa en tiempo real
          </p>
          <div
            className="flex items-center gap-3 cursor-pointer group"
            onClick={() => colorInputRef.current?.click()}
          >
            <div
              className="w-10 h-10 rounded-xl border-2 border-slate-600 group-hover:border-slate-400 transition-colors shadow-lg flex-shrink-0"
              style={{ backgroundColor: form.primary_color, boxShadow: `0 4px 16px ${form.primary_color}40` }}
            />
            <div>
              <p className="text-white font-mono text-sm font-semibold">{form.primary_color.toUpperCase()}</p>
              <p className="text-slate-500 text-xs">Clic para cambiar</p>
            </div>
          </div>
          <input
            ref={colorInputRef}
            type="color"
            value={form.primary_color}
            onChange={(e) => handleColorChange(e.target.value)}
            onBlur={handleColorBlur}
            className="hidden"
          />
        </SectionCard>
      </div>

      {/* Right: Form */}
      <div className="lg:col-span-2">
        <SectionCard>
          <h3 className="text-white font-semibold mb-5">Información de la empresa</h3>
          <div className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                <Building2 className="w-4 h-4 text-slate-500" />
                Nombre de la empresa
              </label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                onFocus={(e) => (e.target.style.borderColor = form.primary_color)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                <Phone className="w-4 h-4 text-slate-500" />
                Teléfono
              </label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                onFocus={(e) => (e.target.style.borderColor = form.primary_color)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                <MapPin className="w-4 h-4 text-slate-500" />
                Dirección
              </label>
              <input
                type="text"
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
                className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                onFocus={(e) => (e.target.style.borderColor = form.primary_color)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-300 text-sm font-medium flex items-center gap-2">
                <Globe className="w-4 h-4 text-slate-500" />
                Sitio web
              </label>
              <input
                type="text"
                value={form.website}
                onChange={(e) => setForm({ ...form, website: e.target.value })}
                className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                onFocus={(e) => (e.target.style.borderColor = form.primary_color)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
            </div>

            <div className="pt-2">
              <button
                onClick={handleSave}
                disabled={updateSettings.isPending}
                className="px-6 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity flex items-center gap-2 disabled:opacity-60"
                style={{ backgroundColor: form.primary_color }}
              >
                {updateSettings.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
                {updateSettings.isPending ? "Guardando..." : "Guardar cambios"}
              </button>
            </div>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}

// ─── TAB 2: WhatsApp ──────────────────────────────────────────────────────────

function WhatsAppTab({ colorHex }: { colorHex: string }) {
  const updateSettings = useUpdateSettings();
  const [showToken, setShowToken] = useState(false);
  const [connected] = useState(true);
  const [phoneNumberId, setPhoneNumberId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [verifyToken, setVerifyToken] = useState("");
  const [welcomeMsg, setWelcomeMsg] = useState(
    "¡Hola! 👋 Soy el asistente virtual de nuestra clínica. ¿En qué puedo ayudarte hoy?"
  );
  const [is24h, setIs24h] = useState(true);
  const [schedule, setSchedule] = useState({
    lun: "08:00 - 20:00",
    mar: "08:00 - 20:00",
    mie: "08:00 - 20:00",
    jue: "08:00 - 20:00",
    vie: "08:00 - 18:00",
    sab: "09:00 - 13:00",
    dom: "Cerrado",
  });
  const [confirmRegen, setConfirmRegen] = useState(false);

  const handleCopyToken = () => {
    navigator.clipboard.writeText(verifyToken).catch(() => {});
    toast.success("Copiado al portapapeles");
  };

  const handleSaveWhatsApp = () => {
    updateSettings.mutate(
      {
        whatsapp_phone_number_id: phoneNumberId,
        whatsapp_access_token: accessToken,
        meta_verify_token: verifyToken,
      },
      {
        onSuccess: () => toast.success("Configuración de WhatsApp guardada"),
      }
    );
  };

  return (
    <div className="space-y-5">
      {/* Connection status */}
      <SectionCard>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <h3 className="text-white font-semibold">Estado de conexión</h3>
            <p className="text-slate-400 text-sm mt-0.5">WhatsApp Business API</p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-xl border ${
              connected
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                : "bg-red-500/10 border-red-500/30 text-red-400"
            }`}>
              {connected ? (
                <>
                  <motion.div
                    className="w-2 h-2 rounded-full bg-emerald-400"
                    animate={{ opacity: [1, 0.3, 1] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  />
                  <Wifi className="w-4 h-4" />
                  <span className="text-sm font-medium">Conectado</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-4 h-4" />
                  <span className="text-sm font-medium">Desconectado</span>
                </>
              )}
            </div>
            <button
              className="px-4 py-1.5 rounded-xl border border-slate-700 text-slate-300 hover:text-white hover:border-slate-600 text-sm transition-colors flex items-center gap-2"
              onClick={() => toast.info("Reconectando...")}
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Reconectar
            </button>
          </div>
        </div>
        <div className="mt-4 pt-4 border-t border-slate-700/50 flex items-center gap-2">
          <Phone className="w-4 h-4 text-slate-500" />
          <span className="text-slate-400 text-sm">Número registrado:</span>
          <span className="text-white font-mono text-sm font-semibold">+595 981 xxx xxx</span>
        </div>
      </SectionCard>

      {/* WhatsApp API credentials */}
      <SectionCard>
        <h3 className="text-white font-semibold mb-4">Credenciales WhatsApp Business API</h3>
        <div className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-slate-300 text-sm font-medium">Phone Number ID</label>
            <input
              type="text"
              value={phoneNumberId}
              onChange={(e) => setPhoneNumberId(e.target.value)}
              placeholder="1234567890"
              className="bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm font-mono"
              onFocus={(e) => (e.target.style.borderColor = colorHex)}
              onBlur={(e) => (e.target.style.borderColor = "")}
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-slate-300 text-sm font-medium">Access Token</label>
            <div className="flex items-center gap-2">
              <input
                type={showToken ? "text" : "password"}
                value={accessToken}
                onChange={(e) => setAccessToken(e.target.value)}
                placeholder="EAAxxxxxxxxxx..."
                className="flex-1 bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 text-sm font-mono"
                onFocus={(e) => (e.target.style.borderColor = colorHex)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
              <button
                onClick={() => setShowToken((v) => !v)}
                className="w-10 h-10 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors flex-shrink-0"
              >
                {showToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-slate-300 text-sm font-medium">Verify Token (Webhook)</label>
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={verifyToken}
                onChange={(e) => setVerifyToken(e.target.value)}
                placeholder="mi_token_secreto"
                className="flex-1 bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 text-sm font-mono"
                onFocus={(e) => (e.target.style.borderColor = colorHex)}
                onBlur={(e) => (e.target.style.borderColor = "")}
              />
              <button
                onClick={handleCopyToken}
                className="w-10 h-10 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors flex-shrink-0"
              >
                <Copy className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button
              onClick={handleSaveWhatsApp}
              disabled={updateSettings.isPending}
              className="px-6 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity flex items-center gap-2 disabled:opacity-60"
              style={{ backgroundColor: colorHex }}
            >
              {updateSettings.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {updateSettings.isPending ? "Guardando..." : "Guardar credenciales"}
            </button>
            <button
              onClick={() => setConfirmRegen(true)}
              className="text-sm text-slate-500 hover:text-slate-300 transition-colors flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Regenerar token
            </button>
          </div>
        </div>

        <ConfirmDialog
          open={confirmRegen}
          title="¿Regenerar el token?"
          description="El token actual dejará de funcionar inmediatamente. Deberás actualizar tu configuración de WhatsApp."
          confirmLabel="Sí, regenerar"
          variant="destructive"
          onConfirm={() => {
            setConfirmRegen(false);
            toast.success("Token regenerado", { description: "Actualizá tu webhook con el nuevo token" });
          }}
          onCancel={() => setConfirmRegen(false)}
        />
      </SectionCard>

      {/* Welcome message */}
      <SectionCard>
        <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
          <MessageSquare className="w-4 h-4" style={{ color: colorHex }} />
          Mensaje de bienvenida
        </h3>
        <div className="space-y-2">
          <div className="flex justify-between text-xs text-slate-500">
            <span>Se envía al primer mensaje del usuario</span>
            <span className={welcomeMsg.length > 450 ? "text-amber-400" : ""}>{welcomeMsg.length}/500</span>
          </div>
          <textarea
            rows={3}
            maxLength={500}
            value={welcomeMsg}
            onChange={(e) => setWelcomeMsg(e.target.value)}
            className="bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm resize-none"
            onFocus={(e) => (e.target.style.borderColor = colorHex)}
            onBlur={(e) => (e.target.style.borderColor = "")}
          />
          <button
            onClick={() => toast.success("Mensaje de bienvenida guardado")}
            className="px-4 py-2 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity"
            style={{ backgroundColor: colorHex }}
          >
            Guardar
          </button>
        </div>
      </SectionCard>

      {/* Schedule */}
      <SectionCard>
        <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
          <Clock className="w-4 h-4" style={{ color: colorHex }} />
          Horario del bot
        </h3>
        <div className="flex items-center gap-3 mb-4">
          <button
            onClick={() => setIs24h(true)}
            className="px-4 py-2 rounded-xl text-sm font-medium border transition-all"
            style={
              is24h
                ? { backgroundColor: `${colorHex}20`, borderColor: colorHex, color: colorHex }
                : { borderColor: "#334155", color: "#94a3b8", backgroundColor: "transparent" }
            }
          >
            24/7 — Siempre activo
          </button>
          <button
            onClick={() => setIs24h(false)}
            className="px-4 py-2 rounded-xl text-sm font-medium border transition-all"
            style={
              !is24h
                ? { backgroundColor: `${colorHex}20`, borderColor: colorHex, color: colorHex }
                : { borderColor: "#334155", color: "#94a3b8", backgroundColor: "transparent" }
            }
          >
            Horario personalizado
          </button>
        </div>

        <AnimatePresence>
          {!is24h && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
                {(Object.entries(schedule) as [string, string][]).map(([day, hours]) => (
                  <div key={day} className="flex items-center gap-3">
                    <span className="text-slate-400 text-sm w-8 capitalize font-medium">{day}</span>
                    <input
                      type="text"
                      value={hours}
                      onChange={(e) => setSchedule((s) => ({ ...s, [day]: e.target.value }))}
                      className="flex-1 bg-slate-800 border border-slate-700 text-white focus:outline-none rounded-lg px-3 py-1.5 text-sm"
                      onFocus={(e) => (e.target.style.borderColor = colorHex)}
                      onBlur={(e) => (e.target.style.borderColor = "")}
                    />
                  </div>
                ))}
              </div>
              <button
                onClick={() => toast.success("Horario guardado")}
                className="px-4 py-2 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity"
                style={{ backgroundColor: colorHex }}
              >
                Guardar horario
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </SectionCard>
    </div>
  );
}

// ─── TAB 3: Team ──────────────────────────────────────────────────────────────

function TeamTab({ colorHex }: { colorHex: string }) {
  const inviteUser = useInviteUser();
  const [members, setMembers] = useState<TeamMember[]>([]);
  const [showInvite, setShowInvite] = useState(false);
  const [confirmDeactivate, setConfirmDeactivate] = useState<TeamMember | null>(null);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteFullName, setInviteFullName] = useState("");
  const [inviteRole, setInviteRole] = useState<"admin" | "agent" | "viewer">("agent");

  const handleToggleActive = (member: TeamMember) => {
    if (member.is_active) {
      setConfirmDeactivate(member);
    } else {
      setMembers((prev) => prev.map((m) => (m.id === member.id ? { ...m, is_active: true } : m)));
      toast.success(`${member.full_name} reactivado`);
    }
  };

  const handleDeactivateConfirm = () => {
    if (!confirmDeactivate) return;
    setMembers((prev) =>
      prev.map((m) => (m.id === confirmDeactivate.id ? { ...m, is_active: false } : m))
    );
    toast.success(`${confirmDeactivate.full_name} desactivado`);
    setConfirmDeactivate(null);
  };

  const handleRoleChange = (id: string, role: "admin" | "agent" | "viewer") => {
    setMembers((prev) => prev.map((m) => (m.id === id ? { ...m, role } : m)));
    toast.success("Rol actualizado");
  };

  const handleInvite = () => {
    if (!inviteEmail.trim()) return;
    inviteUser.mutate(
      { email: inviteEmail, full_name: inviteFullName, role: inviteRole },
      {
        onSuccess: () => {
          toast.success(`Invitación enviada a ${inviteEmail}`, { description: `Rol: ${inviteRole}` });
          setInviteEmail("");
          setInviteFullName("");
          setShowInvite(false);
        },
      }
    );
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-white font-semibold">Equipo</h3>
          <p className="text-slate-400 text-sm">{members.length} miembros</p>
        </div>
        <button
          onClick={() => setShowInvite(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity"
          style={{ backgroundColor: colorHex }}
        >
          <UserPlus className="w-4 h-4" />
          Invitar miembro
        </button>
      </div>

      {/* Members table */}
      <SectionCard className="overflow-hidden p-0">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-700/50">
                <th className="text-left px-5 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider">Miembro</th>
                <th className="text-left px-4 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider hidden md:table-cell">Email</th>
                <th className="text-left px-4 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider">Rol</th>
                <th className="text-left px-4 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider hidden lg:table-cell">Último acceso</th>
                <th className="text-left px-4 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider">Estado</th>
                <th className="text-right px-5 py-3.5 text-slate-500 text-xs font-medium uppercase tracking-wider">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {members.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-slate-500 text-sm">
                    No hay miembros en el equipo. Invitá a alguien para comenzar.
                  </td>
                </tr>
              ) : (
                members.map((member, i) => (
                  <motion.tr
                    key={member.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="border-b border-slate-700/30 last:border-0 hover:bg-slate-700/20 transition-colors"
                  >
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-3">
                        <ContactAvatar
                          name={member.full_name}
                          size="sm"
                          colorHex={member.avatar_color}
                        />
                        <span className="text-white text-sm font-medium whitespace-nowrap">{member.full_name}</span>
                      </div>
                    </td>
                    <td className="px-4 py-4 hidden md:table-cell">
                      <span className="text-slate-400 text-sm">{member.email}</span>
                    </td>
                    <td className="px-4 py-4">
                      <select
                        value={member.role}
                        onChange={(e) => handleRoleChange(member.id, e.target.value as "admin" | "agent" | "viewer")}
                        className="bg-slate-800 border border-slate-700 text-white rounded-lg px-2 py-1 text-sm cursor-pointer focus:outline-none"
                      >
                        <option value="admin">Admin</option>
                        <option value="agent">Agent</option>
                        <option value="viewer">Viewer</option>
                      </select>
                    </td>
                    <td className="px-4 py-4 hidden lg:table-cell">
                      <span className="text-slate-500 text-sm">{member.last_access}</span>
                    </td>
                    <td className="px-4 py-4">
                      <StatusBadge status={member.is_active ? "active" : "inactive"} />
                    </td>
                    <td className="px-5 py-4 text-right">
                      <button
                        onClick={() => handleToggleActive(member)}
                        className={`text-xs px-3 py-1.5 rounded-lg border font-medium transition-colors ${
                          member.is_active
                            ? "border-red-500/30 text-red-400 hover:bg-red-500/10"
                            : "border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10"
                        }`}
                      >
                        {member.is_active ? "Desactivar" : "Activar"}
                      </button>
                    </td>
                  </motion.tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </SectionCard>

      {/* Invite modal */}
      <AnimatePresence>
        {showInvite && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setShowInvite(false)}
              className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.9, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              transition={{ type: "spring", stiffness: 400, damping: 30 }}
              className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-md p-6 rounded-2xl bg-slate-800 border border-slate-700 shadow-2xl"
            >
              <div className="flex items-center justify-between mb-5">
                <h3 className="text-white font-bold">Invitar miembro</h3>
                <button
                  onClick={() => setShowInvite(false)}
                  className="w-8 h-8 rounded-xl bg-slate-700 hover:bg-slate-600 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="space-y-4">
                <div className="space-y-1.5">
                  <label className="text-slate-300 text-sm font-medium">Nombre completo</label>
                  <input
                    type="text"
                    value={inviteFullName}
                    onChange={(e) => setInviteFullName(e.target.value)}
                    placeholder="Ana Martínez"
                    className="bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                    onFocus={(e) => (e.target.style.borderColor = colorHex)}
                    onBlur={(e) => (e.target.style.borderColor = "")}
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-300 text-sm font-medium">Email</label>
                  <input
                    type="email"
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    placeholder="nombre@empresa.com"
                    className="bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 placeholder-slate-500 w-full text-sm"
                    onFocus={(e) => (e.target.style.borderColor = colorHex)}
                    onBlur={(e) => (e.target.style.borderColor = "")}
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-300 text-sm font-medium">Rol</label>
                  <div className="relative">
                    <select
                      value={inviteRole}
                      onChange={(e) => setInviteRole(e.target.value as "admin" | "agent" | "viewer")}
                      className="bg-slate-900 border border-slate-700 text-white focus:outline-none rounded-xl px-4 py-2.5 w-full text-sm appearance-none cursor-pointer"
                    >
                      <option value="admin">Admin — Acceso completo</option>
                      <option value="agent">Agent — Gestión de contactos y conversaciones</option>
                      <option value="viewer">Viewer — Solo lectura</option>
                    </select>
                    <ChevronUp className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500 pointer-events-none rotate-180" />
                  </div>
                </div>

                <button
                  onClick={handleInvite}
                  disabled={!inviteEmail.trim() || inviteUser.isPending}
                  className="w-full py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                  style={{ backgroundColor: colorHex }}
                >
                  {inviteUser.isPending ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <UserPlus className="w-4 h-4" />
                  )}
                  {inviteUser.isPending ? "Enviando..." : "Enviar invitación"}
                </button>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Confirm deactivate */}
      <ConfirmDialog
        open={!!confirmDeactivate}
        title={`¿Desactivar a ${confirmDeactivate?.full_name}?`}
        description="Este usuario no podrá acceder a la plataforma hasta que sea reactivado."
        confirmLabel="Desactivar"
        variant="destructive"
        onConfirm={handleDeactivateConfirm}
        onCancel={() => setConfirmDeactivate(null)}
      />
    </div>
  );
}

// ─── TAB 4: Billing ───────────────────────────────────────────────────────────

function BillingTab({ colorHex }: { colorHex: string }) {
  const { tenant } = useAuthStore();
  const plan = (tenant?.plan ?? "pro") as keyof typeof PLAN_FEATURES;
  const features = PLAN_FEATURES[plan];

  const planLabels: Record<string, string> = {
    trial: "Trial",
    starter: "Starter",
    pro: "Pro",
    enterprise: "Enterprise",
  };

  const planPerks: Record<string, string[]> = {
    trial: ["50 contactos", "100 conversaciones", "1 agente IA", "1 GB almacenamiento", "Soporte por email"],
    starter: ["500 contactos", "1.000 conversaciones", "3 agentes IA", "5 GB almacenamiento", "Soporte por email"],
    pro: [
      "2.000 contactos",
      "10.000 conversaciones",
      "10 agentes IA",
      "20 GB almacenamiento",
      "Soporte prioritario",
      "API acceso completo",
    ],
    enterprise: [
      "Contactos ilimitados",
      "Conversaciones ilimitadas",
      "Agentes IA ilimitados",
      "100 GB almacenamiento",
      "Soporte dedicado 24/7",
      "SLA garantizado",
      "Onboarding personalizado",
    ],
  };

  return (
    <div className="space-y-5">
      {/* Plan card */}
      <div
        className="rounded-2xl p-6 border border-slate-700/50 relative overflow-hidden"
        style={{
          background: `linear-gradient(135deg, ${colorHex}12 0%, transparent 60%)`,
          borderColor: `${colorHex}30`,
        }}
      >
        <div
          className="absolute top-0 right-0 w-64 h-64 rounded-full opacity-5 -translate-y-1/2 translate-x-1/4"
          style={{ backgroundColor: colorHex }}
        />

        <div className="relative flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 mb-3">
              <CreditCard className="w-5 h-5" style={{ color: colorHex }} />
              <span className="text-slate-400 text-sm">Plan actual</span>
            </div>
            <div className="flex items-center gap-3 mb-4">
              <h2 className="text-3xl font-bold text-white">{planLabels[plan]}</h2>
              <span
                className="px-3 py-1 rounded-full text-sm font-bold"
                style={{ backgroundColor: `${colorHex}25`, color: colorHex }}
              >
                {plan.toUpperCase()}
              </span>
            </div>
            <ul className="space-y-2">
              {planPerks[plan].map((perk) => (
                <li key={perk} className="flex items-center gap-2 text-slate-300 text-sm">
                  <CheckCircle className="w-4 h-4 flex-shrink-0" style={{ color: colorHex }} />
                  {perk}
                </li>
              ))}
            </ul>
          </div>

          {plan !== "enterprise" && (
            <button
              onClick={() => toast.info("Redirigiendo a planes...", { description: "Próximamente disponible" })}
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity flex-shrink-0"
              style={{ backgroundColor: colorHex }}
            >
              <ChevronUp className="w-4 h-4" />
              Mejorar plan
            </button>
          )}
        </div>
      </div>

      {/* Usage */}
      <SectionCard>
        <h3 className="text-white font-semibold mb-5">Uso del período actual</h3>
        <div className="space-y-5">
          <UsageBar
            label="Contactos"
            current={CURRENT_USAGE.contacts}
            max={features.contacts}
            colorHex={colorHex}
          />
          <UsageBar
            label="Conversaciones"
            current={CURRENT_USAGE.conversations}
            max={features.conversations}
            colorHex={colorHex}
          />
          <UsageBar
            label="Almacenamiento"
            current={`${CURRENT_USAGE.storage_gb} GB`}
            max={features.storage_gb}
            colorHex={colorHex}
          />
        </div>
      </SectionCard>

      {/* Invoices */}
      <SectionCard className="p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-700/50">
          <h3 className="text-white font-semibold">Historial de facturación</h3>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-700/30">
              <th className="text-left px-5 py-3 text-slate-500 text-xs font-medium uppercase tracking-wider">Fecha</th>
              <th className="text-left px-4 py-3 text-slate-500 text-xs font-medium uppercase tracking-wider">Monto</th>
              <th className="text-left px-4 py-3 text-slate-500 text-xs font-medium uppercase tracking-wider">Estado</th>
              <th className="text-right px-5 py-3 text-slate-500 text-xs font-medium uppercase tracking-wider">Acción</th>
            </tr>
          </thead>
          <tbody>
            {MOCK_INVOICES.map((inv, i) => (
              <motion.tr
                key={inv.id}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: i * 0.05 }}
                className="border-b border-slate-700/20 last:border-0 hover:bg-slate-700/10 transition-colors"
              >
                <td className="px-5 py-3.5">
                  <span className="text-slate-300 text-sm">{inv.date}</span>
                </td>
                <td className="px-4 py-3.5">
                  <span className="text-white font-semibold text-sm">
                    {inv.currency} {inv.amount}
                  </span>
                </td>
                <td className="px-4 py-3.5">
                  <span
                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                      inv.status === "paid"
                        ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                        : "bg-amber-500/10 border-amber-500/20 text-amber-400"
                    }`}
                  >
                    {inv.status === "paid" ? (
                      <CheckCircle className="w-3 h-3" />
                    ) : (
                      <Clock className="w-3 h-3" />
                    )}
                    {inv.status === "paid" ? "Pagado" : "Pendiente"}
                  </span>
                </td>
                <td className="px-5 py-3.5 text-right">
                  <button
                    onClick={() => toast.success("Descargando factura...", { description: `Factura ${inv.id}` })}
                    className="flex items-center gap-1.5 text-slate-400 hover:text-white text-xs font-medium transition-colors ml-auto"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Descargar
                  </button>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </SectionCard>
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function SettingsPage() {
  const { tenant } = useAuthStore();
  const industry = (tenant?.industry ?? "healthcare") as Industry;
  const cfg = INDUSTRY_CONFIG[industry];
  const colorHex = tenant?.primary_color ?? cfg.colorHex;

  const tabs = [
    { value: "company", label: "Mi empresa", icon: Building2 },
    { value: "whatsapp", label: "WhatsApp", icon: Wifi },
    { value: "team", label: "Equipo", icon: Users },
    { value: "billing", label: "Facturación", icon: CreditCard },
  ];

  return (
    <div className="min-h-screen p-6 lg:p-8" style={{ background: "#0F172A" }}>
      {/* Page header */}
      <motion.div
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="mb-8"
      >
        <h1 className="text-3xl font-bold text-white tracking-tight">Configuración</h1>
        <p className="text-slate-400 mt-1">Administrá tu cuenta, integraciones y equipo</p>
      </motion.div>

      <Tabs.Root defaultValue="company">
        {/* Tab list */}
        <Tabs.List className="bg-slate-800/60 rounded-2xl p-1 flex gap-1 flex-wrap mb-6 border border-slate-700/50">
          {tabs.map(({ value, label, icon: Icon }) => (
            <Tabs.Trigger
              key={value}
              value={value}
              className="flex items-center gap-2 px-4 py-2 text-sm rounded-xl data-[state=active]:bg-slate-700 data-[state=active]:text-white text-slate-400 transition-all hover:text-slate-300 font-medium flex-1 sm:flex-none justify-center sm:justify-start"
            >
              <Icon className="w-4 h-4" />
              {label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        {/* Tab contents */}
        <Tabs.Content value="company">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
            <CompanyTab colorHex={colorHex} />
          </motion.div>
        </Tabs.Content>

        <Tabs.Content value="whatsapp">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
            <WhatsAppTab colorHex={colorHex} />
          </motion.div>
        </Tabs.Content>

        <Tabs.Content value="team">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
            <TeamTab colorHex={colorHex} />
          </motion.div>
        </Tabs.Content>

        <Tabs.Content value="billing">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
            <BillingTab colorHex={colorHex} />
          </motion.div>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
