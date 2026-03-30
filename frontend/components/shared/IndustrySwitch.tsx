"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Check, X, Zap } from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { useChangeIndustry } from "@/lib/hooks/use-settings";
import type { Industry } from "@/types";

interface IndustrySwitchProps {
  open: boolean;
  onClose: () => void;
}

export function IndustrySwitch({ open, onClose }: IndustrySwitchProps) {
  const { tenant } = useAuthStore();
  const currentIndustry = tenant?.industry ?? "healthcare";
  const [selected, setSelected] = useState<Industry>(currentIndustry);
  const changeIndustry = useChangeIndustry();

  const handleSwitch = () => {
    if (selected === currentIndustry) {
      onClose();
      return;
    }
    const cfg = INDUSTRY_CONFIG[selected];
    changeIndustry.mutate(
      { industry: selected, color: cfg.colorHex },
      { onSuccess: () => onClose() }
    );
  };

  return (
    <AnimatePresence>
      {open && (
        <>
          {/* Overlay */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50"
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.92, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.92, y: 20 }}
            transition={{ type: "spring", stiffness: 400, damping: 30 }}
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-2xl p-8 rounded-3xl bg-slate-900 border border-slate-700 shadow-2xl"
          >
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-2xl font-bold text-white">Cambiar industria</h2>
                <p className="text-slate-400 mt-1 text-sm">
                  El menú, terminología y agentes IA se adaptan automáticamente
                </p>
              </div>
              <button
                onClick={onClose}
                className="w-9 h-9 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Grid de industrias */}
            <div className="grid grid-cols-2 gap-4 mb-6">
              {(Object.values(INDUSTRY_CONFIG)).map((cfg) => {
                const isSelected = selected === cfg.id;
                const isCurrent = currentIndustry === cfg.id;

                return (
                  <motion.button
                    key={cfg.id}
                    onClick={() => setSelected(cfg.id)}
                    whileHover={{ y: -3, scale: 1.01 }}
                    whileTap={{ scale: 0.98 }}
                    transition={{ type: "spring", stiffness: 400, damping: 25 }}
                    className={`relative p-5 rounded-2xl border-2 text-left cursor-pointer group transition-all ${
                      isSelected
                        ? "border-current bg-slate-800"
                        : "border-slate-700 bg-slate-800/40 hover:border-slate-600 hover:bg-slate-800/70"
                    }`}
                    style={isSelected ? { borderColor: cfg.colorHex } : undefined}
                  >
                    {/* Badge "actual" */}
                    {isCurrent && (
                      <div
                        className="absolute top-3 right-3 text-xs font-medium px-2 py-0.5 rounded-full"
                        style={{ backgroundColor: `${cfg.colorHex}20`, color: cfg.colorHex }}
                      >
                        actual
                      </div>
                    )}

                    {/* Check animado */}
                    <AnimatePresence>
                      {isSelected && !isCurrent && (
                        <motion.div
                          initial={{ scale: 0, opacity: 0 }}
                          animate={{ scale: 1, opacity: 1 }}
                          exit={{ scale: 0, opacity: 0 }}
                          transition={{ type: "spring", stiffness: 500, damping: 25 }}
                          className="absolute top-3 right-3 w-6 h-6 rounded-full flex items-center justify-center text-white"
                          style={{ backgroundColor: cfg.colorHex }}
                        >
                          <Check className="w-3.5 h-3.5" />
                        </motion.div>
                      )}
                    </AnimatePresence>

                    {/* Icono */}
                    <motion.div
                      className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl mb-3"
                      style={{ backgroundColor: `${cfg.colorHex}15` }}
                      animate={{ scale: isSelected ? 1.1 : 1 }}
                      transition={{ type: "spring", stiffness: 300 }}
                    >
                      {cfg.icon}
                    </motion.div>

                    <div className="font-bold text-white text-base mb-1">{cfg.name}</div>
                    <div className="text-slate-400 text-xs mb-3">{cfg.description}</div>

                    {/* Preview del menú */}
                    <div className="space-y-1.5 border-t border-slate-700 pt-3 mt-2">
                      <div className="text-xs text-slate-500 font-medium uppercase tracking-wider mb-2">Menú</div>
                      {cfg.navItems.slice(0, 3).map((item) => (
                        <div key={item.href} className="flex items-center gap-2">
                          <div
                            className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                            style={{ backgroundColor: isSelected ? cfg.colorHex : "#475569" }}
                          />
                          <span className="text-xs text-slate-400">{item.label}</span>
                        </div>
                      ))}
                    </div>

                    {/* Glow selected */}
                    <AnimatePresence>
                      {isSelected && (
                        <motion.div
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          exit={{ opacity: 0 }}
                          className="absolute inset-0 rounded-2xl pointer-events-none"
                          style={{
                            background: `radial-gradient(circle at 20% 80%, ${cfg.colorHex}08, transparent 60%)`,
                          }}
                        />
                      )}
                    </AnimatePresence>
                  </motion.button>
                );
              })}
            </div>

            {/* Footer */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-slate-500 text-sm">
                <Zap className="w-4 h-4" />
                El cambio es instantáneo y reversible
              </div>
              <div className="flex gap-3">
                <button
                  onClick={onClose}
                  className="px-5 py-2.5 rounded-xl border border-slate-700 text-slate-300 hover:border-slate-600 hover:text-white transition-colors text-sm font-medium"
                >
                  Cancelar
                </button>
                <motion.button
                  onClick={handleSwitch}
                  disabled={changeIndustry.isPending || selected === currentIndustry}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="px-5 py-2.5 rounded-xl text-white text-sm font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  style={{ backgroundColor: INDUSTRY_CONFIG[selected].colorHex }}
                >
                  {changeIndustry.isPending ? (
                    <>
                      <motion.div
                        animate={{ rotate: 360 }}
                        transition={{ duration: 0.8, repeat: Infinity, ease: "linear" }}
                        className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full"
                      />
                      Aplicando...
                    </>
                  ) : (
                    <>
                      <Check className="w-4 h-4" />
                      Aplicar cambio
                    </>
                  )}
                </motion.button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
