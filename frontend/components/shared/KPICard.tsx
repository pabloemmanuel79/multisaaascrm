"use client";

import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

interface KPICardProps {
  title: string;
  value: number;
  format?: "number" | "currency" | "percent";
  currency?: string;
  trend?: number; // porcentaje positivo o negativo
  trendLabel?: string;
  icon: React.ReactNode;
  colorHex: string;
  delay?: number;
}

function useCountUp(target: number, duration = 300, delay = 0) {
  const [count, setCount] = useState(0);
  const started = useRef(false);

  useEffect(() => {
    const timeout = setTimeout(() => {
      started.current = true;
      const startTime = performance.now();
      const animate = (now: number) => {
        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        setCount(Math.floor(eased * target));
        if (progress < 1) requestAnimationFrame(animate);
      };
      requestAnimationFrame(animate);
    }, delay);
    return () => clearTimeout(timeout);
  }, [target, duration, delay]);

  return count;
}

function formatValue(value: number, format: string, currency?: string) {
  if (format === "currency") {
    if (currency === "PYG") {
      return `Gs. ${value.toLocaleString("es-PY")}`;
    }
    return `$${value.toLocaleString("es")}`;
  }
  if (format === "percent") return `${value}%`;
  return value.toLocaleString("es");
}

export function KPICard({
  title,
  value,
  format = "number",
  currency,
  trend,
  trendLabel,
  icon,
  colorHex,
  delay = 0,
}: KPICardProps) {
  const count = useCountUp(value, 300, delay);

  const trendPositive = trend !== undefined && trend > 0;
  const trendNegative = trend !== undefined && trend < 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: delay / 1000, duration: 0.18, ease: "easeOut" }}
      className="rounded-2xl p-5 border border-slate-700/50 bg-slate-800/60 backdrop-blur-sm hover:border-slate-600 transition-colors"
    >
      <div className="flex items-start justify-between mb-4">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center"
          style={{ backgroundColor: `${colorHex}20` }}
        >
          <span style={{ color: colorHex }}>{icon}</span>
        </div>
        {trend !== undefined && (
          <div
            className={`flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-lg ${
              trendPositive
                ? "bg-emerald-500/10 text-emerald-400"
                : trendNegative
                ? "bg-red-500/10 text-red-400"
                : "bg-slate-700 text-slate-400"
            }`}
          >
            {trendPositive ? (
              <TrendingUp className="w-3 h-3" />
            ) : trendNegative ? (
              <TrendingDown className="w-3 h-3" />
            ) : (
              <Minus className="w-3 h-3" />
            )}
            {Math.abs(trend)}%
          </div>
        )}
      </div>

      <div className="space-y-1">
        <div className="text-2xl font-bold text-white tabular-nums">
          {formatValue(count, format, currency)}
        </div>
        <div className="text-sm text-slate-400">{title}</div>
        {trendLabel && (
          <div className="text-xs text-slate-500">{trendLabel}</div>
        )}
      </div>
    </motion.div>
  );
}
