/**
 * Hooks de autenticación — login, register, logout.
 */
"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { apiClient, ApiError } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth";
import type { AuthResponse, IndustryTemplate } from "@/types";

// ─── Login ────────────────────────────────────────────────────────────────────

interface LoginPayload {
  email: string;
  password: string;
}

export function useLogin() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);

  return useMutation({
    mutationFn: (payload: LoginPayload) =>
      apiClient.post<AuthResponse>("/auth/login", payload, { skipAuth: true }),

    onSuccess: (data) => {
      setAuth(data.access_token, data.refresh_token, data.user, data.tenant);
      router.push("/dashboard");
    },

    onError: (error) => {
      if (error instanceof ApiError) {
        if (error.status === 401) {
          toast.error("Credenciales incorrectas. Verificá tu email y contraseña.");
        } else {
          toast.error(error.message || "Error al iniciar sesión");
        }
      } else {
        toast.error("Sin conexión. Verificá tu internet e intentá de nuevo.");
      }
    },
  });
}

// ─── Register ─────────────────────────────────────────────────────────────────

interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  company_name: string;
  industry: string;
}

export function useRegister() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);

  return useMutation({
    mutationFn: (payload: RegisterPayload) =>
      apiClient.post<AuthResponse>("/auth/register", payload, { skipAuth: true }),

    onSuccess: (data) => {
      setAuth(data.access_token, data.refresh_token, data.user, data.tenant);
      toast.success(`¡Bienvenido, ${data.user.full_name.split(" ")[0]}! Tu cuenta fue creada.`);
      router.push("/dashboard");
    },

    onError: (error) => {
      if (error instanceof ApiError) {
        if (error.status === 409) {
          toast.error("Ya existe una cuenta con ese email.");
        } else {
          toast.error(error.message || "Error al crear la cuenta");
        }
      } else {
        toast.error("Sin conexión. Verificá tu internet e intentá de nuevo.");
      }
    },
  });
}

// ─── Logout ───────────────────────────────────────────────────────────────────

export function useLogout() {
  const router = useRouter();
  const clearAuth = useAuthStore((s) => s.clearAuth);

  return useMutation({
    mutationFn: () => apiClient.post<void>("/auth/logout").catch(() => {}),

    onSettled: () => {
      clearAuth();
      router.push("/login");
    },
  });
}

// ─── Demo seed ────────────────────────────────────────────────────────────────

export function useDemoSeed() {
  return useMutation({
    mutationFn: (industry: string) =>
      apiClient.post<{ message: string }>("/api/demo/seed", { industry }),

    onSuccess: () => {
      toast.success("Datos demo cargados. Recargando...");
    },

    onError: () => {
      toast.error("No se pudo cargar los datos demo");
    },
  });
}

// ─── Industries ───────────────────────────────────────────────────────────────

import { useQuery } from "@tanstack/react-query";

export function useIndustries() {
  return useQuery({
    queryKey: ["industries"],
    queryFn: () => apiClient.get<IndustryTemplate[]>("/api/industries"),
    staleTime: Infinity, // Las industrias no cambian
  });
}
