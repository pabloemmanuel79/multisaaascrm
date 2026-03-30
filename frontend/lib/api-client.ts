/**
 * Cliente API centralizado con auto-token, refresh y manejo de errores.
 * Todos los fetches de la app pasan por aquí.
 */

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    public body: { error: string; details?: unknown }
  ) {
    super(body.error);
    this.name = "ApiError";
  }
}

interface RequestOptions extends RequestInit {
  /** Sobreescribe el token auto-inyectado */
  token?: string;
  /** Skippear auto-inject de token (login/register) */
  skipAuth?: boolean;
}

// ─── Token refresh (mutex para evitar múltiples refreshes simultáneos) ────────

let isRefreshing = false;
let refreshQueue: Array<(token: string | null) => void> = [];

async function tryRefreshToken(): Promise<string | null> {
  if (isRefreshing) {
    return new Promise((resolve) => refreshQueue.push(resolve));
  }
  isRefreshing = true;

  try {
    const { useAuthStore } = await import("@/stores/auth");
    const state = useAuthStore.getState();
    const refreshToken = state.refreshToken;

    if (!refreshToken) {
      state.clearAuth();
      refreshQueue.forEach((cb) => cb(null));
      refreshQueue = [];
      return null;
    }

    const response = await fetch(`${BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });

    if (!response.ok) {
      state.clearAuth();
      refreshQueue.forEach((cb) => cb(null));
      refreshQueue = [];
      return null;
    }

    const data = await response.json();
    const newAccess: string = data.access_token;
    const newRefresh: string = data.refresh_token ?? refreshToken;
    state.setTokens(newAccess, newRefresh);

    refreshQueue.forEach((cb) => cb(newAccess));
    refreshQueue = [];
    return newAccess;
  } catch {
    const { useAuthStore } = await import("@/stores/auth");
    useAuthStore.getState().clearAuth();
    refreshQueue.forEach((cb) => cb(null));
    refreshQueue = [];
    return null;
  } finally {
    isRefreshing = false;
  }
}

// ─── Core request ─────────────────────────────────────────────────────────────

async function request<T>(
  path: string,
  options: RequestOptions = {},
  _isRetry = false
): Promise<T> {
  const { token: explicitToken, skipAuth, ...init } = options;

  let authToken = explicitToken;
  if (!skipAuth && !explicitToken) {
    const { useAuthStore } = await import("@/stores/auth");
    authToken = useAuthStore.getState().accessToken ?? undefined;
  }

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string>),
  };
  if (authToken) headers["Authorization"] = `Bearer ${authToken}`;

  const response = await fetch(`${BASE_URL}${path}`, { ...init, headers });

  if (response.status === 401 && !_isRetry && !skipAuth) {
    const newToken = await tryRefreshToken();
    if (newToken) return request<T>(path, { ...options, token: newToken }, true);
    throw new ApiError(401, { error: "Sesión expirada. Iniciá sesión nuevamente." });
  }

  if (!response.ok) {
    const body = await response.json().catch(() => ({ error: "Error desconocido" }));
    throw new ApiError(response.status, body);
  }

  if (response.status === 204) return {} as T;
  return response.json() as Promise<T>;
}

export const apiClient = {
  get: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { method: "GET", ...options }),

  post: <T>(path: string, data?: unknown, options?: RequestOptions) =>
    request<T>(path, {
      method: "POST",
      body: data ? JSON.stringify(data) : undefined,
      ...options,
    }),

  put: <T>(path: string, data?: unknown, options?: RequestOptions) =>
    request<T>(path, {
      method: "PUT",
      body: data ? JSON.stringify(data) : undefined,
      ...options,
    }),

  patch: <T>(path: string, data?: unknown, options?: RequestOptions) =>
    request<T>(path, {
      method: "PATCH",
      body: data ? JSON.stringify(data) : undefined,
      ...options,
    }),

  delete: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { method: "DELETE", ...options }),
};
