"use client";

import { useState, useEffect } from "react";
import { QueryClient, QueryClientProvider, MutationCache, QueryCache } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { Toaster, toast } from "sonner";
import { ApiError } from "@/lib/api-client";

function makeQueryClient() {
  return new QueryClient({
    queryCache: new QueryCache({
      onError: (error) => {
        if (error instanceof ApiError) {
          if (error.status === 401) {
            // El api-client ya maneja el logout — solo mostrar toast
            toast.error("Tu sesión expiró. Iniciá sesión nuevamente.");
          } else if (error.status >= 500) {
            toast.error("Error del servidor. Intentá de nuevo en unos segundos.");
          } else if (error.status === 0 || error.message === "Failed to fetch") {
            toast.error("Sin conexión. Verificá tu internet.", {
              id: "network-error", // evitar duplicados
            });
          }
        }
      },
    }),

    mutationCache: new MutationCache({
      onError: (error) => {
        if (error instanceof ApiError) {
          if (error.status === 401) {
            // El api-client + middleware lo manejan — no hacer nada extra
          } else if (error.status >= 500) {
            // Los hooks individuales muestran su propio toast
          }
        } else if (
          error instanceof TypeError &&
          error.message === "Failed to fetch"
        ) {
          toast.error("Sin conexión — reintentando...", {
            id: "network-error",
          });
        }
      },
    }),

    defaultOptions: {
      queries: {
        staleTime: 30_000,
        gcTime: 5 * 60_000,
        retry: (failureCount, error) => {
          // No reintentar en 401, 403, 404
          if (error instanceof ApiError && error.status < 500 && error.status >= 400) {
            return false;
          }
          return failureCount < 2;
        },
        refetchOnWindowFocus: false,
      },
    },
  });
}

let browserQueryClient: QueryClient | undefined;

function getQueryClient() {
  if (typeof window === "undefined") {
    // Servidor: siempre crear uno nuevo
    return makeQueryClient();
  }
  // Browser: reusar el mismo
  if (!browserQueryClient) browserQueryClient = makeQueryClient();
  return browserQueryClient;
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => getQueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
        {children}
        <Toaster
          richColors
          position="top-right"
          toastOptions={{
            style: {
              background: "#1E293B",
              border: "1px solid rgba(148,163,184,0.2)",
              color: "#F1F5F9",
            },
          }}
        />
      </ThemeProvider>
    </QueryClientProvider>
  );
}
