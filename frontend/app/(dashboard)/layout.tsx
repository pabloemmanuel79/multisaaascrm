"use client";

import { useState } from "react";
import Link from "next/link";
import type { Route } from "next";
import { usePathname, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard,
  Users,
  MessageSquare,
  Bot,
  Settings,
  Stethoscope,
  Shield,
  Building2,
  GraduationCap,
  Bell,
  LogOut,
  Menu,
  X,
  ChevronRight,
  Zap,
  RefreshCw,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { useUIStore } from "@/stores/ui";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { IndustrySwitch } from "@/components/shared/IndustrySwitch";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { useLogout } from "@/lib/hooks/use-auth";
import { useDashboardAlerts } from "@/lib/hooks/use-dashboard";

const ICON_MAP: Record<string, React.ComponentType<{ className?: string }>> = {
  LayoutDashboard,
  Users,
  MessageSquare,
  Bot,
  Settings,
  Stethoscope,
  Shield,
  Building2,
  GraduationCap,
};

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { tenant, user } = useAuthStore();
  const { sidebarOpen, toggleSidebar } = useUIStore();
  const [industrySwitchOpen, setIndustrySwitchOpen] = useState(false);
  const logoutMutation = useLogout();
  const { data: alerts = [] } = useDashboardAlerts();

  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];
  const unreadAlerts = alerts.length;

  const handleLogout = () => {
    logoutMutation.mutate();
  };

  // Breadcrumb desde pathname
  const segments = pathname.split("/").filter(Boolean);
  const breadcrumb = segments.map((seg, i) => ({
    label: seg.charAt(0).toUpperCase() + seg.slice(1),
    href: "/" + segments.slice(0, i + 1).join("/"),
    isLast: i === segments.length - 1,
  }));

  return (
    <div className="flex h-screen overflow-hidden" style={{ background: "#0F172A" }}>
      {/* ─── SIDEBAR ─── */}
      <AnimatePresence mode="wait">
        {sidebarOpen && (
          <motion.aside
            initial={{ x: -240, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: -240, opacity: 0 }}
            transition={{ type: "spring", stiffness: 400, damping: 40 }}
            className="w-60 flex-shrink-0 flex flex-col h-full border-r border-slate-700/50"
            style={{ background: "#1E293B" }}
          >
            {/* Logo */}
            <div className="p-5 border-b border-slate-700/50">
              <div className="flex items-center gap-3">
                <div
                  className="w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0"
                  style={{ backgroundColor: `${cfg.colorHex}25` }}
                >
                  <Zap className="w-5 h-5" style={{ color: cfg.colorHex }} />
                </div>
                <div className="min-w-0">
                  <div className="font-bold text-white text-sm truncate">
                    {tenant?.name ?? "AgentCRM"}
                  </div>
                  <div className="text-xs flex items-center gap-1" style={{ color: cfg.colorHex }}>
                    <span>{cfg.icon}</span>
                    <span>{cfg.name}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Navegación */}
            <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
              {cfg.navItems.map((item) => {
                const Icon = ICON_MAP[item.icon];
                const isActive = pathname === item.href || pathname.startsWith(item.href + "/");

                return (
                  <Link
                    key={item.href}
                    href={item.href as Route}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all group ${
                      isActive
                        ? "text-white"
                        : "text-slate-400 hover:text-white hover:bg-slate-700/50"
                    }`}
                    style={isActive ? { backgroundColor: `${cfg.colorHex}20`, color: cfg.colorHex } : undefined}
                  >
                    {Icon && (
                      <Icon
                        className="w-4 h-4 flex-shrink-0 transition-colors"
                      />
                    )}
                    <span>{item.label}</span>
                    {isActive && (
                      <motion.div
                        layoutId="active-indicator"
                        className="ml-auto w-1.5 h-1.5 rounded-full"
                        style={{ backgroundColor: cfg.colorHex }}
                      />
                    )}
                  </Link>
                );
              })}
            </nav>

            {/* Botón cambiar industria */}
            <div className="p-3 border-t border-slate-700/50">
              <button
                onClick={() => setIndustrySwitchOpen(true)}
                className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-400 hover:text-white hover:bg-slate-700/50 transition-all group"
              >
                <RefreshCw className="w-4 h-4 flex-shrink-0" />
                <span>Cambiar industria</span>
              </button>
            </div>

            {/* Usuario */}
            <div className="p-3 border-t border-slate-700/50">
              <div className="flex items-center gap-3 px-2 py-2">
                <ContactAvatar name={user?.full_name ?? "U"} size="sm" colorHex={cfg.colorHex} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-white truncate">
                    {user?.full_name ?? "Usuario"}
                  </div>
                  <div className="text-xs text-slate-500 truncate">{user?.role}</div>
                </div>
                <button
                  onClick={handleLogout}
                  className="text-slate-500 hover:text-red-400 transition-colors flex-shrink-0"
                  title="Cerrar sesión"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>

      {/* ─── CONTENIDO PRINCIPAL ─── */}
      <div className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Topbar */}
        <header className="h-14 flex-shrink-0 flex items-center px-4 gap-4 border-b border-slate-700/50" style={{ background: "#0F172A" }}>
          {/* Toggle sidebar */}
          <button
            onClick={toggleSidebar}
            className="text-slate-400 hover:text-white transition-colors"
          >
            {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>

          {/* Breadcrumb */}
          <nav className="flex items-center gap-1 text-sm flex-1 min-w-0">
            {breadcrumb.map((crumb, i) => (
              <span key={crumb.href} className="flex items-center gap-1 min-w-0">
                {i > 0 && <ChevronRight className="w-3.5 h-3.5 text-slate-600 flex-shrink-0" />}
                {crumb.isLast ? (
                  <span className="text-white font-medium truncate">{crumb.label}</span>
                ) : (
                  <Link href={crumb.href as Route} className="text-slate-400 hover:text-white transition-colors truncate">
                    {crumb.label}
                  </Link>
                )}
              </span>
            ))}
          </nav>

          {/* Acciones topbar */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Botón cambiar industria (destacado en topbar) */}
            <motion.button
              onClick={() => setIndustrySwitchOpen(true)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-medium transition-colors"
              style={{
                backgroundColor: `${cfg.colorHex}15`,
                color: cfg.colorHex,
                border: `1px solid ${cfg.colorHex}30`,
              }}
            >
              <span>{cfg.icon}</span>
              <span>Cambiar industria</span>
            </motion.button>

            {/* Notificaciones */}
            <button className="relative w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors">
              <Bell className="w-4 h-4" />
              {unreadAlerts > 0 && (
                <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-red-500" />
              )}
            </button>
          </div>
        </header>

        {/* Contenido */}
        <main className="flex-1 overflow-y-auto p-6">
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
          >
            {children}
          </motion.div>
        </main>
      </div>

      {/* Modal IndustrySwitch */}
      <IndustrySwitch
        open={industrySwitchOpen}
        onClose={() => setIndustrySwitchOpen(false)}
      />
    </div>
  );
}
