/**
 * Hooks de pipeline (deals) — con optimistic updates para drag & drop.
 */
"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { Deal, PipelineData } from "@/types";

// ─── Tipos ────────────────────────────────────────────────────────────────────

export interface DealCreatePayload {
  title: string;
  contact_id: string;
  stage: string;
  value?: number;
  currency?: string;
  custom_fields?: Record<string, unknown>;
  probability?: number;
  end_date?: string;
}

export interface DealUpdatePayload extends Partial<DealCreatePayload> {
  status?: "open" | "won" | "lost";
}

// ─── Pipeline completo ────────────────────────────────────────────────────────

export function usePipeline() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["pipeline"],
    queryFn: () => apiClient.get<PipelineData>("/api/deals/pipeline"),
    enabled: isAuthenticated,
    staleTime: 30_000,
  });
}

// ─── Deal individual ──────────────────────────────────────────────────────────

export function useDeal(id: string) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["deal", id],
    queryFn: () => apiClient.get<Deal>(`/api/deals/${id}`),
    enabled: isAuthenticated && !!id,
    staleTime: 30_000,
  });
}

// ─── Crear deal ───────────────────────────────────────────────────────────────

export function useCreateDeal() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (payload: DealCreatePayload) =>
      apiClient.post<Deal>("/api/deals", payload),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pipeline"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success("Deal creado exitosamente.");
    },

    onError: () => {
      toast.error("No se pudo crear el deal.");
    },
  });
}

// ─── Mover stage (con optimistic update para drag & drop) ────────────────────

interface MoveStagePaload {
  dealId: string;
  newStage: string;
}

export function useMoveStage() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: ({ dealId, newStage }: MoveStagePaload) =>
      apiClient.put<Deal>(`/api/deals/${dealId}/stage`, { stage: newStage }),

    // Optimistic update: mover el deal en el pipeline local inmediatamente
    onMutate: async ({ dealId, newStage }) => {
      await qc.cancelQueries({ queryKey: ["pipeline"] });
      const previous = qc.getQueryData<PipelineData>(["pipeline"]);

      qc.setQueryData<PipelineData>(["pipeline"], (old) => {
        if (!old) return old;

        const newStages = old.stages.map((stage) => {
          // Quitar el deal del stage origen
          const filteredDeals = stage.deals.filter((d) => d.id !== dealId);
          // Encontrar el deal
          const deal = stage.deals.find((d) => d.id === dealId);

          if (deal && stage.name === newStage) {
            // Ya está en el stage destino (no debería pasar)
            return stage;
          }

          if (stage.name === newStage && deal) {
            return {
              ...stage,
              deals: [...filteredDeals, { ...deal, stage: newStage }],
              count: filteredDeals.length + 1,
            };
          }

          return {
            ...stage,
            deals: filteredDeals,
            count: filteredDeals.length,
          };
        });

        // Si el stage destino no encontró el deal, buscarlo en todos
        let movedDeal: Deal | undefined;
        old.stages.forEach((s) => {
          const found = s.deals.find((d) => d.id === dealId);
          if (found) movedDeal = { ...found, stage: newStage };
        });

        return {
          stages: newStages.map((stage) => {
            if (stage.name === newStage && movedDeal) {
              const alreadyHas = stage.deals.some((d) => d.id === dealId);
              if (!alreadyHas) {
                return {
                  ...stage,
                  deals: [...stage.deals, movedDeal],
                  count: stage.deals.length + 1,
                };
              }
            }
            return stage;
          }),
        };
      });

      return { previous };
    },

    onError: (_err, _vars, context) => {
      // Rollback en caso de error
      if (context?.previous) {
        qc.setQueryData(["pipeline"], context.previous);
      }
      toast.error("No se pudo mover el deal.");
    },

    onSettled: () => {
      qc.invalidateQueries({ queryKey: ["pipeline"] });
    },
  });
}

// ─── Actualizar deal ──────────────────────────────────────────────────────────

export function useUpdateDeal(id: string) {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (payload: DealUpdatePayload) =>
      apiClient.put<Deal>(`/api/deals/${id}`, payload),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pipeline"] });
      qc.invalidateQueries({ queryKey: ["deal", id] });
      toast.success("Deal actualizado.");
    },

    onError: () => {
      toast.error("No se pudo actualizar el deal.");
    },
  });
}

// ─── Eliminar deal ────────────────────────────────────────────────────────────

export function useDeleteDeal() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.delete<void>(`/api/deals/${id}`),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pipeline"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success("Deal eliminado.");
    },

    onError: () => {
      toast.error("No se pudo eliminar el deal.");
    },
  });
}
