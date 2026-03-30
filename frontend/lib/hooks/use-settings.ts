/**
 * Hooks de configuración del tenant.
 */
"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { Tenant } from "@/types";

interface TenantSettingsPayload {
  name?: string;
  primary_color?: string;
  industry?: string;
  logo_url?: string;
  whatsapp_phone_number_id?: string;
  whatsapp_access_token?: string;
  meta_verify_token?: string;
}

export function useUpdateSettings() {
  const qc = useQueryClient();
  const { tenant, updateTenant } = useAuthStore();

  return useMutation({
    mutationFn: (payload: TenantSettingsPayload) =>
      apiClient.put<Tenant>(`/api/tenants/${tenant?.id}/settings`, payload),

    onMutate: async (payload) => {
      // Actualizar el store de auth optimísticamente
      if (payload.primary_color !== undefined || payload.name !== undefined || payload.industry !== undefined) {
        updateTenant(payload as Partial<Tenant>);
      }
    },

    onSuccess: (updated) => {
      updateTenant(updated);
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success("Configuración guardada exitosamente.");
    },

    onError: () => {
      toast.error("No se pudo guardar la configuración.");
    },
  });
}

// ─── Cambiar industria (IndustrySwitch) ───────────────────────────────────────

export function useChangeIndustry() {
  const qc = useQueryClient();
  const { updateTenant } = useAuthStore();
  const { tenant } = useAuthStore();

  return useMutation({
    mutationFn: async ({ industry, color }: { industry: string; color: string }) => {
      // 1. Actualizar industria en el servidor
      const updated = await apiClient.put<Tenant>(
        `/api/tenants/${tenant?.id}/settings`,
        { industry, primary_color: color }
      );
      // 2. Cargar datos demo del nuevo rubro
      await apiClient.post<void>("/api/demo/seed", { industry });
      return updated;
    },

    onMutate: ({ industry, color }) => {
      // Optimistic: cambiar visualmente de inmediato
      updateTenant({ industry: industry as Tenant["industry"], primary_color: color });
    },

    onSuccess: (updated) => {
      updateTenant(updated);
      // Invalidar TODOS los queries de datos para cargar los del nuevo rubro
      qc.invalidateQueries();
      toast.success(`Industria cambiada exitosamente.`);
    },

    onError: () => {
      toast.error("No se pudo cambiar la industria.");
    },
  });
}

// ─── Invitar usuario al equipo ────────────────────────────────────────────────

interface InvitePayload {
  email: string;
  full_name: string;
  role: "admin" | "agent" | "viewer";
}

export function useInviteUser() {
  return useMutation({
    mutationFn: (payload: InvitePayload) =>
      apiClient.post<void>("/api/users/invite", payload),

    onSuccess: (_, { email }) => {
      toast.success(`Invitación enviada a ${email}.`);
    },

    onError: () => {
      toast.error("No se pudo enviar la invitación.");
    },
  });
}
