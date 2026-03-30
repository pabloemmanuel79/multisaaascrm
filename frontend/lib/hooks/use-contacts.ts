/**
 * Hooks de contactos — lista, detalle, crear, actualizar.
 */
"use client";

import { useQuery, useMutation, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { Contact, ContactDetail, PaginatedResponse } from "@/types";

// ─── Tipos ────────────────────────────────────────────────────────────────────

export interface ContactFilters {
  page?: number;
  per_page?: number;
  search?: string;
  status?: string;
  lead_source?: string;
  assigned_agent_id?: string;
}

export interface ContactCreatePayload {
  full_name: string;
  phone_whatsapp: string;
  email?: string;
  document_number?: string;
  city?: string;
  lead_source?: string;
  custom_fields?: Record<string, unknown>;
}

export interface ContactUpdatePayload extends Partial<ContactCreatePayload> {
  score?: number;
  status?: "active" | "inactive";
}

// ─── Lista de contactos ───────────────────────────────────────────────────────

export function useContacts(filters: ContactFilters = {}) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const params = new URLSearchParams();
  if (filters.page) params.set("page", String(filters.page));
  if (filters.per_page) params.set("per_page", String(filters.per_page));
  if (filters.search) params.set("search", filters.search);
  if (filters.status) params.set("status", filters.status);
  if (filters.lead_source) params.set("lead_source", filters.lead_source);
  if (filters.assigned_agent_id) params.set("assigned_agent_id", filters.assigned_agent_id);

  const query = params.toString();

  return useQuery({
    queryKey: ["contacts", filters],
    queryFn: () =>
      apiClient.get<PaginatedResponse<Contact>>(
        `/api/contacts${query ? `?${query}` : ""}`
      ),
    enabled: isAuthenticated,
    placeholderData: keepPreviousData,
    staleTime: 30_000,
  });
}

// ─── Detalle de contacto ──────────────────────────────────────────────────────

export function useContact(id: string) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return useQuery({
    queryKey: ["contact", id],
    queryFn: () => apiClient.get<ContactDetail>(`/api/contacts/${id}`),
    enabled: isAuthenticated && !!id,
    staleTime: 30_000,
  });
}

// ─── Crear contacto ───────────────────────────────────────────────────────────

export function useCreateContact() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (payload: ContactCreatePayload) =>
      apiClient.post<Contact>("/api/contacts", payload),

    onSuccess: (newContact) => {
      // Actualizar lista
      qc.invalidateQueries({ queryKey: ["contacts"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success(`Contacto "${newContact.full_name}" creado exitosamente.`);
    },

    onError: () => {
      toast.error("No se pudo crear el contacto. Intentá de nuevo.");
    },
  });
}

// ─── Actualizar contacto ──────────────────────────────────────────────────────

export function useUpdateContact(id: string) {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (payload: ContactUpdatePayload) =>
      apiClient.put<Contact>(`/api/contacts/${id}`, payload),

    onSuccess: (updated) => {
      qc.setQueryData(["contact", id], (old: ContactDetail | undefined) =>
        old ? { ...old, ...updated } : old
      );
      qc.invalidateQueries({ queryKey: ["contacts"] });
      toast.success("Contacto actualizado.");
    },

    onError: () => {
      toast.error("No se pudo actualizar el contacto.");
    },
  });
}

// ─── Eliminar contacto ────────────────────────────────────────────────────────

export function useDeleteContact() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => apiClient.delete<void>(`/api/contacts/${id}`),

    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["contacts"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      toast.success("Contacto eliminado.");
    },

    onError: () => {
      toast.error("No se pudo eliminar el contacto.");
    },
  });
}
