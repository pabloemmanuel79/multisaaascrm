"use client";

import { useState } from "react";
import Link from "next/link";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { motion, AnimatePresence } from "framer-motion";
import { Check, Loader2, ArrowRight, ArrowLeft, Zap } from "lucide-react";
import { useRegister, useIndustries } from "@/lib/hooks/use-auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import type { Industry } from "@/types";

// ─── Schemas ───────────────────────────────────────────────────────────────

const step1Schema = z.object({
  full_name: z.string().min(2, "Nombre requerido"),
  email: z.string().email("Email inválido"),
  password: z.string().min(6, "Mínimo 6 caracteres"),
  tenant_name: z.string().min(2, "Nombre de empresa requerido"),
});

type Step1Form = z.infer<typeof step1Schema>;

// ─── Componente ────────────────────────────────────────────────────────────

export default function RegisterPage() {
  const [step, setStep] = useState(1);
  const [step1Data, setStep1Data] = useState<Step1Form | null>(null);
  const [selectedIndustry, setSelectedIndustry] = useState<Industry | null>(null);

  const { data: industries = [] } = useIndustries();
  const registerMutation = useRegister();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Step1Form>({ resolver: zodResolver(step1Schema) });

  const onStep1 = (data: Step1Form) => {
    setStep1Data(data);
    setStep(2);
  };

  const onStep2 = () => {
    if (!selectedIndustry || !step1Data) return;
    setStep(3);
    registerMutation.mutate({
      full_name: step1Data.full_name,
      email: step1Data.email,
      password: step1Data.password,
      company_name: step1Data.tenant_name,
      industry: selectedIndustry,
    });
  };

  return (
    <div className="min-h-screen flex" style={{ background: "#0F172A" }}>
      {/* Panel izquierdo */}
      <div className="hidden lg:flex flex-col justify-between w-2/5 p-12 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-violet-600/15 via-transparent to-blue-600/10" />
        <div
          className="absolute inset-0 opacity-5"
          style={{
            backgroundImage:
              "linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)",
            backgroundSize: "40px 40px",
          }}
        />
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-500 flex items-center justify-center">
            <Zap className="w-6 h-6 text-white" />
          </div>
          <span className="text-white font-bold text-xl">AgentCRM</span>
        </div>

        <div className="relative z-10 space-y-6">
          <h1 className="text-4xl font-bold text-white leading-tight">
            Tu CRM con
            <br />
            <span className="text-violet-400">inteligencia artificial</span>
          </h1>
          <p className="text-slate-400">
            Configurá tu cuenta en 2 minutos y empezá a usar agentes IA que trabajan por vos.
          </p>

          {/* Pasos */}
          <div className="space-y-3 pt-4">
            {[
              { n: 1, label: "Tus datos" },
              { n: 2, label: "Tu industria" },
              { n: 3, label: "Listo para usar" },
            ].map(({ n, label }) => (
              <div key={n} className={`flex items-center gap-3 transition-opacity ${step >= n ? "opacity-100" : "opacity-30"}`}>
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-sm font-bold transition-colors ${step > n ? "bg-violet-500 text-white" : step === n ? "bg-violet-500/20 border border-violet-500 text-violet-400" : "bg-slate-800 text-slate-500"}`}>
                  {step > n ? <Check className="w-4 h-4" /> : n}
                </div>
                <span className={step >= n ? "text-slate-200" : "text-slate-500"}>{label}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 text-slate-600 text-sm">
          © 2025 AgentCRM
        </div>
      </div>

      {/* Panel derecho */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-2xl">
          <AnimatePresence mode="wait">
            {/* ─── PASO 1: Datos ─── */}
            {step === 1 && (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: 30 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -30 }}
                transition={{ duration: 0.3 }}
                className="space-y-6"
              >
                <div>
                  <div className="text-violet-400 text-sm font-medium mb-2">PASO 1 DE 2</div>
                  <h2 className="text-3xl font-bold text-white">Creá tu cuenta</h2>
                  <p className="text-slate-400 mt-2">Ingresá los datos de tu empresa</p>
                </div>

                <form onSubmit={handleSubmit(onStep1)} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="col-span-2 space-y-2">
                      <label className="text-sm font-medium text-slate-300">Nombre completo</label>
                      <input
                        {...register("full_name")}
                        placeholder="Tu nombre"
                        className="w-full px-4 py-3 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-colors"
                      />
                      {errors.full_name && <p className="text-red-400 text-sm">{errors.full_name.message}</p>}
                    </div>

                    <div className="col-span-2 space-y-2">
                      <label className="text-sm font-medium text-slate-300">Nombre de la empresa</label>
                      <input
                        {...register("tenant_name")}
                        placeholder="Mi Empresa S.A."
                        className="w-full px-4 py-3 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-colors"
                      />
                      {errors.tenant_name && <p className="text-red-400 text-sm">{errors.tenant_name.message}</p>}
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-medium text-slate-300">Email</label>
                      <input
                        {...register("email")}
                        type="email"
                        placeholder="vos@empresa.com"
                        className="w-full px-4 py-3 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-colors"
                      />
                      {errors.email && <p className="text-red-400 text-sm">{errors.email.message}</p>}
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-medium text-slate-300">Contraseña</label>
                      <input
                        {...register("password")}
                        type="password"
                        placeholder="••••••••"
                        className="w-full px-4 py-3 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 transition-colors"
                      />
                      {errors.password && <p className="text-red-400 text-sm">{errors.password.message}</p>}
                    </div>
                  </div>

                  <button
                    type="submit"
                    className="w-full py-3 px-4 rounded-xl bg-violet-600 hover:bg-violet-500 text-white font-semibold transition-colors flex items-center justify-center gap-2 mt-2"
                  >
                    Continuar <ArrowRight className="w-4 h-4" />
                  </button>
                </form>

                <p className="text-center text-slate-500 text-sm">
                  ¿Ya tenés cuenta?{" "}
                  <Link href="/login" className="text-violet-400 hover:text-violet-300 font-medium transition-colors">
                    Ingresá acá
                  </Link>
                </p>
              </motion.div>
            )}

            {/* ─── PASO 2: Selector de industria ─── */}
            {step === 2 && (
              <motion.div
                key="step2"
                initial={{ opacity: 0, x: 30 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -30 }}
                transition={{ duration: 0.3 }}
                className="space-y-6"
              >
                <div>
                  <div className="text-violet-400 text-sm font-medium mb-2">PASO 2 DE 2</div>
                  <h2 className="text-3xl font-bold text-white">¿Cuál es tu industria?</h2>
                  <p className="text-slate-400 mt-2">Personalizamos el CRM y los agentes IA según tu rubro</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  {industries.map((industry) => {
                    const cfg = INDUSTRY_CONFIG[industry.id];
                    const isSelected = selectedIndustry === industry.id;
                    return (
                      <motion.button
                        key={industry.id}
                        onClick={() => setSelectedIndustry(industry.id)}
                        whileHover={{ y: -4, scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                        transition={{ type: "spring", stiffness: 400, damping: 25 }}
                        className={`relative p-5 rounded-2xl border-2 text-left transition-all cursor-pointer group ${
                          isSelected
                            ? "border-current bg-slate-800"
                            : "border-slate-700 bg-slate-800/50 hover:border-slate-600 hover:bg-slate-800"
                        }`}
                        style={isSelected ? { borderColor: cfg.colorHex } : undefined}
                      >
                        {/* Check animado */}
                        <AnimatePresence>
                          {isSelected && (
                            <motion.div
                              initial={{ scale: 0, opacity: 0 }}
                              animate={{ scale: 1, opacity: 1 }}
                              exit={{ scale: 0, opacity: 0 }}
                              transition={{ type: "spring", stiffness: 500, damping: 25 }}
                              className="absolute top-4 right-4 w-6 h-6 rounded-full flex items-center justify-center text-white"
                              style={{ backgroundColor: cfg.colorHex }}
                            >
                              <Check className="w-4 h-4" />
                            </motion.div>
                          )}
                        </AnimatePresence>

                        {/* Icono */}
                        <div
                          className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl mb-4 transition-all group-hover:scale-110"
                          style={{ backgroundColor: `${cfg.colorHex}20` }}
                        >
                          {cfg.icon}
                        </div>

                        {/* Nombre */}
                        <div className="font-bold text-white text-lg mb-1">{cfg.name}</div>
                        <div className="text-slate-400 text-sm mb-3">{cfg.description}</div>

                        {/* Agentes incluidos */}
                        <div className="space-y-1">
                          {cfg.agents.slice(0, 2).map((agent) => (
                            <div key={agent} className="flex items-center gap-2">
                              <div
                                className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                                style={{ backgroundColor: cfg.colorHex }}
                              />
                              <span className="text-xs text-slate-500">{agent}</span>
                            </div>
                          ))}
                          <div className="flex items-center gap-2">
                            <div
                              className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                              style={{ backgroundColor: cfg.colorHex }}
                            />
                            <span className="text-xs text-slate-500">+{industry.pipeline_stages.length} etapas de pipeline</span>
                          </div>
                        </div>

                        {/* Glow on hover/selected */}
                        {isSelected && (
                          <div
                            className="absolute inset-0 rounded-2xl opacity-5 pointer-events-none"
                            style={{ background: `radial-gradient(circle at center, ${cfg.colorHex}, transparent)` }}
                          />
                        )}
                      </motion.button>
                    );
                  })}
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => setStep(1)}
                    className="px-6 py-3 rounded-xl border border-slate-700 text-slate-300 hover:border-slate-600 hover:text-white transition-colors flex items-center gap-2"
                  >
                    <ArrowLeft className="w-4 h-4" /> Volver
                  </button>
                  <button
                    onClick={onStep2}
                    disabled={!selectedIndustry || registerMutation.isPending}
                    className="flex-1 py-3 px-4 rounded-xl bg-violet-600 hover:bg-violet-500 text-white font-semibold transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                  >
                    Crear mi cuenta <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </motion.div>
            )}

            {/* ─── PASO 3: Loading animado ─── */}
            {step === 3 && (
              <motion.div
                key="step3"
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.4 }}
                className="flex flex-col items-center justify-center py-16 space-y-8"
              >
                <div className="relative">
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                    className="w-20 h-20 rounded-full border-4 border-violet-500/20 border-t-violet-500"
                  />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <Zap className="w-8 h-8 text-violet-400" />
                  </div>
                </div>

                <div className="text-center space-y-2">
                  <h3 className="text-2xl font-bold text-white">Configurando tu cuenta</h3>
                  <p className="text-slate-400">Cargando agentes IA y datos de demo...</p>
                </div>

                <div className="w-64 space-y-3">
                  {[
                    { label: "Creando workspace", delay: 0 },
                    { label: "Configurando agentes IA", delay: 0.5 },
                    { label: "Cargando datos de demo", delay: 1.0 },
                  ].map(({ label, delay }) => (
                    <motion.div
                      key={label}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay, duration: 0.4 }}
                      className="flex items-center gap-3"
                    >
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ delay: delay + 0.3, type: "spring" }}
                        className="w-5 h-5 rounded-full bg-violet-500 flex items-center justify-center flex-shrink-0"
                      >
                        <Check className="w-3 h-3 text-white" />
                      </motion.div>
                      <span className="text-slate-300 text-sm">{label}</span>
                    </motion.div>
                  ))}
                </div>

                <motion.div
                  animate={{ opacity: [0.5, 1, 0.5] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                  className="flex items-center gap-2 text-violet-400 text-sm"
                >
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Redirigiendo al dashboard...
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
