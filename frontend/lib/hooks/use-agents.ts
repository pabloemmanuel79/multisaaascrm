/**
 * Hooks de agentes IA — config, toggle, test chat.
 */
"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { AgentConfig } from "@/types";

// ─── Lista de agentes ─────────────────────────────────────────────────────────

export function useAgents() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["agents"],
    queryFn: () => apiClient.get<AgentConfig[]>("/api/agents/config"),
    enabled: isAuthenticated,
    staleTime: 60_000,
  });
}

// ─── Actualizar config de agente ──────────────────────────────────────────────

interface AgentUpdatePayload {
  enabled?: boolean;
  model?: string;
  temperature?: number;
  system_prompt?: string;
}

export function useUpdateAgent() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: ({ name, payload }: { name: string; payload: AgentUpdatePayload }) =>
      apiClient.put<AgentConfig>(`/api/agents/config/${name}`, payload),

    onMutate: async ({ name, payload }) => {
      // Optimistic update del toggle
      await qc.cancelQueries({ queryKey: ["agents"] });
      const previous = qc.getQueryData<AgentConfig[]>(["agents"]);

      qc.setQueryData<AgentConfig[]>(["agents"], (old = []) =>
        old.map((agent) =>
          agent.name === name ? { ...agent, ...payload } : agent
        )
      );

      return { previous };
    },

    onError: (_err, _vars, context) => {
      if (context?.previous) qc.setQueryData(["agents"], context.previous);
      toast.error("No se pudo actualizar el agente.");
    },

    onSuccess: (_, { name, payload }) => {
      if (payload.enabled !== undefined) {
        toast.success(
          payload.enabled
            ? "Agente activado exitosamente."
            : "Agente desactivado."
        );
      } else {
        toast.success("Configuración guardada.");
      }
    },

    onSettled: () => {
      qc.invalidateQueries({ queryKey: ["agents"] });
    },
  });
}

// ─── Test de agente ───────────────────────────────────────────────────────────

interface AgentTestPayload {
  agent_name: string;
  message: string;
}

interface AgentTestResponse {
  response: string;
  latency_ms: number;
  agent_name: string;
  action?: string;
}

export function useTestAgent() {
  return useMutation({
    mutationFn: (payload: AgentTestPayload) =>
      apiClient.post<AgentTestResponse>("/api/agents/test", payload),

    onError: () => {
      toast.error("No se pudo probar el agente. Verificá que esté activo.");
    },
  });
}
