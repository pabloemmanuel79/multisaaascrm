import type { ConversationStatus, DealStatus } from "@/types";

type Status = ConversationStatus | DealStatus | "active" | "inactive" | string;

const STATUS_CONFIG: Record<string, { label: string; className: string }> = {
  active: { label: "Activo", className: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" },
  inactive: { label: "Inactivo", className: "bg-slate-700 text-slate-400 border-slate-600" },
  open: { label: "Abierto", className: "bg-blue-500/10 text-blue-400 border-blue-500/20" },
  won: { label: "Ganado", className: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" },
  lost: { label: "Perdido", className: "bg-red-500/10 text-red-400 border-red-500/20" },
  waiting: { label: "Esperando", className: "bg-amber-500/10 text-amber-400 border-amber-500/20" },
  human: { label: "Humano", className: "bg-violet-500/10 text-violet-400 border-violet-500/20" },
  closed: { label: "Cerrado", className: "bg-slate-700 text-slate-400 border-slate-600" },
};

interface StatusBadgeProps {
  status: Status;
  label?: string;
  size?: "sm" | "md";
}

export function StatusBadge({ status, label, size = "sm" }: StatusBadgeProps) {
  const config = STATUS_CONFIG[status] ?? {
    label: label ?? status,
    className: "bg-slate-700 text-slate-300 border-slate-600",
  };

  return (
    <span
      className={`inline-flex items-center border rounded-full font-medium ${
        size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm"
      } ${config.className}`}
    >
      {label ?? config.label}
    </span>
  );
}
