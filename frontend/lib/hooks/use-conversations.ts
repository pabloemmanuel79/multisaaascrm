/**
 * Hooks de conversaciones y mensajes — con soporte WebSocket.
 */
"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { Conversation, Message, PaginatedResponse } from "@/types";

// ─── Tipos ────────────────────────────────────────────────────────────────────

export interface ConversationFilters {
  page?: number;
  per_page?: number;
  status?: string;
  search?: string;
}

// ─── Lista de conversaciones ──────────────────────────────────────────────────

export function useConversations(filters: ConversationFilters = {}) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.per_page) params.set("per_page", String(filters.per_page));
  if (filters.status) params.set("status", filters.status);
  if (filters.search) params.set("search", filters.search);

  const query = params.toString();

  return useQuery({
    queryKey: ["conversations", filters],
    queryFn: () =>
      apiClient.get<PaginatedResponse<Conversation>>(
        `/api/conversations${query ? `?${query}` : ""}`
      ),
    enabled: isAuthenticated,
    staleTime: 15_000,
    refetchInterval: 30_000,
  });
}

// ─── Mensajes de conversación ─────────────────────────────────────────────────

export function useMessages(conversationId: string) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["messages", conversationId],
    queryFn: () =>
      apiClient.get<Message[]>(`/api/conversations/${conversationId}/messages`),
    enabled: isAuthenticated && !!conversationId,
    staleTime: 10_000,
    refetchInterval: 15_000,
  });
}

// ─── Enviar mensaje ───────────────────────────────────────────────────────────

interface SendMessagePayload {
  content: string;
  message_type?: "text" | "image" | "document";
}

export function useSendMessage(conversationId: string) {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (payload: SendMessagePayload) =>
      apiClient.post<Message>(
        `/api/conversations/${conversationId}/messages`,
        payload
      ),

    onSuccess: (newMessage) => {
      // Agregar mensaje optimísticamente al cache
      qc.setQueryData<Message[]>(["messages", conversationId], (old = []) => [
        ...old,
        newMessage,
      ]);
      qc.invalidateQueries({ queryKey: ["conversations"] });
    },

    onError: () => {
      toast.error("No se pudo enviar el mensaje.");
    },
  });
}

// ─── Takeover (humano toma control) ──────────────────────────────────────────

export function useTakeover(conversationId: string) {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: () =>
      apiClient.post<Conversation>(
        `/api/conversations/${conversationId}/takeover`
      ),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["conversations"] });
      toast.success("Tomaste el control de la conversación.");
    },

    onError: () => {
      toast.error("No se pudo tomar el control.");
    },
  });
}

// ─── Restore (devolver al agente IA) ──────────────────────────────────────────

export function useRestoreAgent(conversationId: string) {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: () =>
      apiClient.post<Conversation>(
        `/api/conversations/${conversationId}/restore`
      ),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["conversations"] });
      toast.success("Conversación devuelta al agente IA.");
    },

    onError: () => {
      toast.error("No se pudo restaurar el agente.");
    },
  });
}

// ─── Cerrar conversación ──────────────────────────────────────────────────────

export function useCloseConversation() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (conversationId: string) =>
      apiClient.post<Conversation>(
        `/api/conversations/${conversationId}/close`
      ),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["conversations"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success("Conversación cerrada.");
    },

    onError: () => {
      toast.error("No se pudo cerrar la conversación.");
    },
  });
}
