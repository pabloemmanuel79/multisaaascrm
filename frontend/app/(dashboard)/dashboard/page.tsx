"use client";

import { useState } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Users,
  TrendingUp,
  Sparkles,
  Trophy,
  AlertCircle,
  Info,
  AlertTriangle,
  UserPlus,
  DollarSign,
  ArrowRight,
  Activity,
  MessageSquare,
} from "lucide-react";
import { motion } from "framer-motion";
import Link from "next/link";
import type { Route } from "next";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { useDashboardSummary } from "@/lib/hooks/use-dashboard";
import { useWebSocket } from "@/lib/websocket";
import { KPICard } from "@/components/shared/KPICard";
import { KPICardSkeleton } from "@/components/shared/LoadingSkeleton";

// ─── Datos de gráficos ─────────────────────────────────────────────────────

function generateAreaData() {
  return Array.from({ length: 30 }, (_, i) => ({
    day: i + 1,
    contactos: Math.floor(Math.random() * 15) + 5,
    conversaciones: Math.floor(Math.random() * 20) + 8,
    deals: Math.floor(Math.random() * 8) + 1,
  }));
}

// ─── Custom Tooltip ────────────────────────────────────────────────────────

function CustomTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ color: string; name: string; value: number }>;
  label?: string | number;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-xl p-3 text-sm shadow-xl">
      <div className="text-slate-400 mb-2 font-medium">Día {label}</div>
      {payload.map((entry) => (
        <div key={entry.name} className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full" style={{ backgroundColor: entry.color }} />
          <span className="text-slate-300">{entry.name}:</span>
          <span className="text-white font-semibold">{entry.value}</span>
        </div>
      ))}
    </div>
  );
}

// ─── Helpers ───────────────────────────────────────────────────────────────

function AlertIcon({ type }: { type: string }) {
  if (type === "warning") return <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />;
  if (type === "error") return <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />;
  return <Info className="w-4 h-4 text-blue-400 flex-shrink-0" />;
}

function FeedIcon({ type }: { type: string }) {
  const base = "w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0";
  if (type === "contact_created")
    return <div className={`${base} bg-blue-500/15`}><UserPlus className="w-3.5 h-3.5 text-blue-400" /></div>;
  if (type === "deal_won")
    return <div className={`${base} bg-emerald-500/15`}><Trophy className="w-3.5 h-3.5 text-emerald-400" /></div>;
  if (type === "deal_updated")
    return <div className={`${base} bg-amber-500/15`}><TrendingUp className="w-3.5 h-3.5 text-amber-400" /></div>;
  return <div className={`${base} bg-violet-500/15`}><MessageSquare className="w-3.5 h-3.5 text-violet-400" /></div>;
}

function timeAgo(dateStr: string) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "Justo ahora";
  if (mins < 60) return `Hace ${mins}m`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `Hace ${hours}h`;
  return `Hace ${Math.floor(hours / 24)}d`;
}

// ─── Página ────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const tenant = useAuthStore((s) => s.tenant);
  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];

  const { data: summary, isLoading: summaryLoading } = useDashboardSummary();
  const kpis = summary?.kpis;
  const alerts = summary?.alerts ?? [];
  const feed = summary?.feed ?? [];
  const charts = summary?.charts;

  // WebSocket para tiempo real
  useWebSocket(tenant?.id);

  // Area chart data: use API data if available, fallback to generated demo data
  const [fallbackAreaData] = useState(() => generateAreaData());
  const areaData = charts?.area ?? fallbackAreaData;

  // Donut chart data: use API data if available, fallback to static defaults
  const defaultPipelineData = [
    { name: "Prospecto", value: 8, color: "#3B82F6" },
    { name: "En proceso", value: 5, color: cfg.colorHex },
    { name: "Propuesta", value: 3, color: "#F59E0B" },
    { name: "Ganado", value: 12, color: "#10B981" },
  ];
  const pipelineData = charts?.donut ?? defaultPipelineData;

  const kpiCards = [
    {
      title: cfg.contactsLabel,
      value: kpis?.total_contacts ?? 0,
      format: "number" as const,
      trend: 12,
      trendLabel: `+${kpis?.new_contacts_month ?? 0} este mes`,
      icon: <Users className="w-5 h-5" />,
      colorHex: cfg.colorHex,
      delay: 0,
    },
    {
      title: `${cfg.dealsLabel} activos`,
      value: kpis?.active_deals ?? 0,
      format: "number" as const,
      trend: 8,
      trendLabel: `${kpis?.deals_won_month ?? 0} ganados este mes`,
      icon: <TrendingUp className="w-5 h-5" />,
      colorHex: "#10B981",
      delay: 40,
    },
    {
      title: "Ingresos del mes",
      value: kpis?.revenue_month ?? 0,
      format: "currency" as const,
      currency: "PYG",
      trend: 23,
      trendLabel: "vs mes anterior",
      icon: <DollarSign className="w-5 h-5" />,
      colorHex: "#F59E0B",
      delay: 80,
    },
    {
      title: "Resolución IA",
      value: kpis?.ai_resolution_rate ?? 0,
      format: "percent" as const,
      trend: 5,
      trendLabel: `${kpis?.active_conversations ?? 0} conv. activas`,
      icon: <Sparkles className="w-5 h-5" />,
      colorHex: "#8B5CF6",
      delay: 120,
    },
  ];

  return (
    <div className="space-y-6 max-w-7xl">
      {/* Encabezado */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">
            {cfg.icon} {cfg.name} · Vista general del negocio
          </p>
        </div>
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm">
          <Activity className="w-3.5 h-3.5" />
          <span>Live</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        {summaryLoading
          ? Array.from({ length: 4 }).map((_, i) => <KPICardSkeleton key={i} />)
          : kpiCards.map((kpi) => <KPICard key={kpi.title} {...kpi} />)}
      </div>

      {/* Gráficos */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Area Chart */}
        <div className="xl:col-span-2 rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60">
          <div className="mb-5">
            <h3 className="text-white font-semibold">Actividad últimos 30 días</h3>
            <p className="text-slate-400 text-sm mt-0.5">Contactos, conversaciones y deals</p>
          </div>
          {summaryLoading ? (
            <div className="h-52 bg-slate-700/30 rounded-xl animate-pulse" />
          ) : (
            <ResponsiveContainer width="100%" height={210}>
              <AreaChart data={areaData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="gradContactos" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={cfg.colorHex} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={cfg.colorHex} stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradConversaciones" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradDeals" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="day" tick={{ fill: "#64748B", fontSize: 11 }} tickLine={false} axisLine={false} interval={4} />
                <YAxis tick={{ fill: "#64748B", fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="contactos" name={cfg.contactsLabel} stroke={cfg.colorHex} strokeWidth={2} fill="url(#gradContactos)" />
                <Area type="monotone" dataKey="conversaciones" name="Conversaciones" stroke="#8B5CF6" strokeWidth={2} fill="url(#gradConversaciones)" />
                <Area type="monotone" dataKey="deals" name={cfg.dealsLabel} stroke="#10B981" strokeWidth={2} fill="url(#gradDeals)" />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Donut Chart */}
        <div className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60">
          <div className="mb-5">
            <h3 className="text-white font-semibold">Pipeline</h3>
            <p className="text-slate-400 text-sm mt-0.5">{cfg.dealsLabel} por etapa</p>
          </div>
          {summaryLoading ? (
            <div className="h-52 bg-slate-700/30 rounded-xl animate-pulse" />
          ) : (
            <>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie data={pipelineData} cx="50%" cy="50%" innerRadius={50} outerRadius={75} paddingAngle={3} dataKey="value">
                    {pipelineData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} stroke="transparent" />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1E293B",
                      border: "1px solid #334155",
                      borderRadius: "12px",
                      color: "#fff",
                      fontSize: "13px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-2 mt-2">
                {pipelineData.map((item) => (
                  <div key={item.name} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: item.color }} />
                      <span className="text-slate-400">{item.name}</span>
                    </div>
                    <span className="text-white font-semibold">{item.value}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Alertas + Feed */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Alertas IA */}
        <div className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4" style={{ color: cfg.colorHex }} />
              <h3 className="text-white font-semibold">Alertas IA</h3>
            </div>
            <span className="text-xs text-slate-500 bg-slate-700 px-2 py-1 rounded-lg">
              {alerts.length} alertas
            </span>
          </div>
          <div className="space-y-3">
            {summaryLoading
              ? Array.from({ length: 2 }).map((_, i) => (
                  <div key={i} className="h-16 bg-slate-700/30 rounded-xl animate-pulse" />
                ))
              : alerts.length === 0
              ? (
                  <div className="flex flex-col items-center justify-center py-8 text-center">
                    <Sparkles className="w-8 h-8 text-slate-600 mb-2" />
                    <p className="text-slate-400 text-sm font-medium">Sin alertas activas</p>
                    <p className="text-slate-600 text-xs mt-0.5">Todo funciona correctamente</p>
                  </div>
                )
              : alerts.map((alert) => (
                  <motion.div
                    key={alert.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    className={`flex items-start gap-3 p-4 rounded-xl border ${
                      alert.type === "warning"
                        ? "bg-amber-500/5 border-amber-500/15"
                        : alert.type === "error"
                        ? "bg-red-500/5 border-red-500/15"
                        : "bg-blue-500/5 border-blue-500/15"
                    }`}
                  >
                    <AlertIcon type={alert.type} />
                    <div className="flex-1 min-w-0">
                      <div className="text-white text-sm font-medium">{alert.title}</div>
                      <div className="text-slate-400 text-xs mt-0.5">{alert.message}</div>
                    </div>
                    {alert.action_url && (
                      <Link href={alert.action_url as Route} className="flex-shrink-0 text-slate-500 hover:text-white transition-colors">
                        <ArrowRight className="w-4 h-4" />
                      </Link>
                    )}
                  </motion.div>
                ))}
          </div>
        </div>

        {/* Feed actividad */}
        <div className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4" style={{ color: cfg.colorHex }} />
              <h3 className="text-white font-semibold">Actividad reciente</h3>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              En vivo
            </div>
          </div>
          <div className="space-y-1">
            {summaryLoading
              ? Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="h-12 bg-slate-700/30 rounded-xl animate-pulse" />
                ))
              : feed.length === 0
              ? (
                  <div className="flex flex-col items-center justify-center py-8 text-center">
                    <Activity className="w-8 h-8 text-slate-600 mb-2" />
                    <p className="text-slate-400 text-sm font-medium">Sin actividad reciente</p>
                    <p className="text-slate-600 text-xs mt-0.5">Las acciones del equipo aparecerán aquí</p>
                  </div>
                )
              : feed.slice(0, 8).map((item) => (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, y: -8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.25 }}
                    className="flex items-center gap-3 p-2.5 rounded-xl hover:bg-slate-700/30 transition-colors"
                  >
                    <FeedIcon type={item.type} />
                    <div className="flex-1 min-w-0">
                      <div className="text-white text-sm truncate">{item.description}</div>
                    </div>
                    <div className="text-xs text-slate-500 flex-shrink-0">{timeAgo(item.created_at)}</div>
                  </motion.div>
                ))}
          </div>
        </div>
      </div>
    </div>
  );
}
