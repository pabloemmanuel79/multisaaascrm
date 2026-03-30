"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { Home, ArrowLeft, SearchX } from "lucide-react";

export default function NotFound() {
  return (
    <div
      className="min-h-screen flex items-center justify-center p-6"
      style={{ background: "#0F172A" }}
    >
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        className="text-center max-w-md w-full"
      >
        {/* Ícono */}
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.2, type: "spring", stiffness: 200 }}
          className="flex justify-center mb-8"
        >
          <div className="w-24 h-24 rounded-3xl bg-slate-800 border border-slate-700 flex items-center justify-center">
            <SearchX className="w-12 h-12 text-slate-400" />
          </div>
        </motion.div>

        {/* Código y título */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          <p className="text-8xl font-black text-slate-700 mb-2 leading-none">
            404
          </p>
          <h1 className="text-2xl font-bold text-slate-100 mb-3">
            Página no encontrada
          </h1>
          <p className="text-slate-400 mb-10 leading-relaxed">
            La página que buscás no existe o fue movida.
            <br />
            Verificá la URL o volvé al inicio.
          </p>
        </motion.div>

        {/* Botones */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="flex flex-col sm:flex-row gap-3 justify-center"
        >
          <button
            onClick={() => window.history.back()}
            className="flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700 hover:text-white transition-colors text-sm font-medium"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          <Link
            href="/dashboard"
            className="flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-medium transition-opacity hover:opacity-90"
            style={{ background: "#3B82F6" }}
          >
            <Home className="w-4 h-4" />
            Ir al dashboard
          </Link>
        </motion.div>

        {/* Decoración de fondo */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none -z-10">
          <div
            className="absolute top-1/4 left-1/2 -translate-x-1/2 w-96 h-96 rounded-full opacity-5 blur-3xl"
            style={{ background: "#3B82F6" }}
          />
        </div>
      </motion.div>
    </div>
  );
}
