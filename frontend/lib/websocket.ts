/**
 * Hook de WebSocket — conecta a /ws/dashboard para eventos en tiempo real.
 *
 * Eventos recibidos:
 *   new_message    → invalida queries de messages + conversations
 *   deal_updated   → invalida queries de pipeline
 *   alert_created  → invalida queries de alerts
 *   feed_item      → invalida queries de feed
 *   kpi_updated    → invalida queries de kpis
 */
"use client";

import { useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
const RECONNECT_DELAY_MS = 3000;
const MAX_RECONNECT_ATTEMPTS = 10;

interface WsEvent {
  type:
    | "new_message"
    | "deal_updated"
    | "alert_created"
    | "feed_item"
    | "kpi_updated"
    | "conversation_status"
    | "ping";
  data?: Record<string, unknown>;
  conversation_id?: string;
}

export function useWebSocket(tenantId: string | undefined) {
  const qc = useQueryClient();
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttempts = useRef(0);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isUnmounted = useRef(false);

  const handleMessage = useCallback(
    (event: MessageEvent) => {
      try {
        const msg: WsEvent = JSON.parse(event.data);

        switch (msg.type) {
          case "new_message":
            // Invalidar mensajes de la conversación específica + lista de conversaciones
            if (msg.conversation_id) {
              qc.invalidateQueries({ queryKey: ["messages", msg.conversation_id] });
            }
            qc.invalidateQueries({ queryKey: ["conversations"] });
            break;

          case "deal_updated":
            qc.invalidateQueries({ queryKey: ["pipeline"] });
            qc.invalidateQueries({ queryKey: ["kpis"] });
            break;

          case "alert_created":
            qc.invalidateQueries({ queryKey: ["alerts"] });
            // Mostrar toast para alertas importantes
            if (msg.data?.type === "error") {
              toast.error(String(msg.data?.title ?? "Nueva alerta"), {
                description: String(msg.data?.message ?? ""),
              });
            }
            break;

          case "feed_item":
            qc.invalidateQueries({ queryKey: ["feed"] });
            break;

          case "kpi_updated":
            qc.invalidateQueries({ queryKey: ["kpis"] });
            break;

          case "conversation_status":
            qc.invalidateQueries({ queryKey: ["conversations"] });
            break;

          case "ping":
            // Keepalive — responder con pong
            wsRef.current?.send(JSON.stringify({ type: "pong" }));
            break;
        }
      } catch {
        // Mensaje mal formado — ignorar
      }
    },
    [qc]
  );

  const connect = useCallback(() => {
    if (isUnmounted.current || !tenantId) return;

    const token = (() => {
      try {
        const raw = localStorage.getItem("agentcrm-auth");
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        return parsed?.state?.accessToken ?? null;
      } catch {
        return null;
      }
    })();

    if (!token) return;

    const url = `${WS_BASE}/ws/dashboard?tenant_id=${tenantId}&token=${token}`;

    try {
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => {
        reconnectAttempts.current = 0;
      };

      ws.onmessage = handleMessage;

      ws.onclose = (e) => {
        if (isUnmounted.current) return;
        // No reconectar si fue cierre normal (1000) o sin autenticación (4001)
        if (e.code === 1000 || e.code === 4001) return;

        if (reconnectAttempts.current < MAX_RECONNECT_ATTEMPTS) {
          reconnectAttempts.current++;
          const delay = Math.min(RECONNECT_DELAY_MS * reconnectAttempts.current, 30_000);
          reconnectTimer.current = setTimeout(connect, delay);
        } else {
          toast.error("Sin conexión en tiempo real. Recargá la página.");
        }
      };

      ws.onerror = () => {
        // El onclose se va a disparar después — no hacer nada extra
      };
    } catch {
      // WebSocket no disponible (SSR, etc.) — ignorar
    }
  }, [tenantId, handleMessage]);

  useEffect(() => {
    isUnmounted.current = false;
    connect();

    return () => {
      isUnmounted.current = true;
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      if (wsRef.current) {
        wsRef.current.close(1000, "unmounted");
        wsRef.current = null;
      }
    };
  }, [connect]);

  // Exponer estado de conexión (para debug / UI)
  const getReadyState = () => wsRef.current?.readyState ?? WebSocket.CLOSED;

  return { getReadyState };
}
