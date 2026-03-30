/**
 * Hooks de datos del dashboard — KPIs, gráficos, alertas, feed.
 */
"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { DashboardKPIs, Alert, ActivityItem, DashboardCharts, DashboardSummary } from "@/types";

// ─── KPIs ─────────────────────────────────────────────────────────────────────

export function useDashboardKPIs() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["kpis"],
    queryFn: () => apiClient.get<DashboardKPIs>("/api/dashboard/kpis"),
    enabled: isAuthenticated,
    staleTime: 60_000,        // 1 minuto
    refetchInterval: 120_000, // Refetch automático cada 2 min
  });
}

// ─── Charts ───────────────────────────────────────────────────────────────────

export function useDashboardCharts() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["charts"],
    queryFn: () => apiClient.get<DashboardCharts>("/api/dashboard/charts"),
    enabled: isAuthenticated,
    staleTime: 300_000, // 5 minutos
  });
}

export function useDashboardSummary() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => apiClient.get<DashboardSummary>("/api/dashboard/summary"),
    enabled: isAuthenticated,
    staleTime: 60_000,
    refetchInterval: 120_000,
  });
}

// ─── Alerts ───────────────────────────────────────────────────────────────────

export function useDashboardAlerts() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["alerts"],
    queryFn: () => apiClient.get<Alert[]>("/api/dashboard/alerts"),
    enabled: isAuthenticated,
    staleTime: 30_000,
    refetchInterval: 60_000,
  });
}

export function useDismissAlert() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (alertId: string) =>
      apiClient.delete<void>(`/api/dashboard/alerts/${alertId}`),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["alerts"] });
    },
  });
}

// ─── Activity Feed ────────────────────────────────────────────────────────────

export function useDashboardFeed() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["feed"],
    queryFn: () => apiClient.get<ActivityItem[]>("/api/dashboard/feed"),
    enabled: isAuthenticated,
    staleTime: 30_000,
    refetchInterval: 60_000,
  });
}
