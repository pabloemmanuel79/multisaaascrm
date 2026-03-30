/**
 * Store de autenticación — Zustand.
 * Persiste: tokens, tenant activo, usuario actual.
 * También setea cookie para el middleware de Next.js.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User, Tenant } from "@/types";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  tenant: Tenant | null;
  isAuthenticated: boolean;

  setAuth: (accessToken: string, refreshToken: string, user: User, tenant: Tenant) => void;
  setTokens: (accessToken: string, refreshToken: string) => void;
  clearAuth: () => void;
  updateTenant: (partial: Partial<Tenant>) => void;
}

function setCookie(name: string, value: string, maxAge: number) {
  if (typeof document === "undefined") return;
  document.cookie = `${name}=${value}; path=/; max-age=${maxAge}; SameSite=Lax`;
}

function clearCookie(name: string) {
  if (typeof document === "undefined") return;
  document.cookie = `${name}=; path=/; max-age=0`;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      tenant: null,
      isAuthenticated: false,

      setAuth: (accessToken, refreshToken, user, tenant) => {
        setCookie("agentcrm-session", "1", 86400 * 7); // 7 días
        set({ accessToken, refreshToken, user, tenant, isAuthenticated: true });
      },

      setTokens: (accessToken, refreshToken) => {
        set({ accessToken, refreshToken });
      },

      clearAuth: () => {
        clearCookie("agentcrm-session");
        set({
          accessToken: null,
          refreshToken: null,
          user: null,
          tenant: null,
          isAuthenticated: false,
        });
      },

      updateTenant: (partial) =>
        set((state) => ({
          tenant: state.tenant ? { ...state.tenant, ...partial } : null,
        })),
    }),
    {
      name: "agentcrm-auth",
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        tenant: state.tenant,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
