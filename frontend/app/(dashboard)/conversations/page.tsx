"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  MessageSquare,
  Bot,
  User,
  Send,
  Search,
  MoreHorizontal,
  UserCheck,
  Zap,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth";
import { INDUSTRY_CONFIG } from "@/lib/industry-config";
import { ContactAvatar } from "@/components/shared/ContactAvatar";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { EmptyState } from "@/components/shared/EmptyState";
import { CardSkeleton } from "@/components/shared/LoadingSkeleton";
import {
  useConversations,
  useMessages,
  useSendMessage,
  useTakeover,
  useRestoreAgent,
} from "@/lib/hooks/use-conversations";
import { useWebSocket } from "@/lib/websocket";
import type { ConversationStatus } from "@/types";

// ─── Status tab definition ────────────────────────────────────────────────────

type StatusTab = "all" | ConversationStatus;

const STATUS_TABS: Array<{ id: StatusTab; label: string }> = [
  { id: "all", label: "Todas" },
  { id: "active", label: "Activas" },
  { id: "waiting", label: "Esperando" },
  { id: "human", label: "Humano" },
  { id: "closed", label: "Cerradas" },
];

// ─── Helpers ──────────────────────────────────────────────────────────────────

function formatTime(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const diffDays = Math.floor(
    (now.getTime() - d.getTime()) / (1000 * 60 * 60 * 24)
  );
  if (diffDays === 0) {
    return d.toLocaleTimeString("es-PY", { hour: "2-digit", minute: "2-digit" });
  }
  if (diffDays === 1) return "Ayer";
  return d.toLocaleDateString("es-PY", { day: "2-digit", month: "2-digit" });
}

function formatMessageTime(iso: string): string {
  return new Date(iso).toLocaleTimeString("es-PY", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ─── Typing indicator ─────────────────────────────────────────────────────────

function TypingIndicator() {
  return (
    <div className="flex justify-end mb-3">
      <div className="flex flex-col items-end gap-1">
        <div className="flex items-center gap-1 mb-0.5">
          <Bot className="w-3 h-3 text-slate-500" />
        </div>
        <div className="bg-blue-500/15 border border-blue-500/20 rounded-2xl rounded-tr-sm px-4 py-3">
          <div className="flex items-center gap-1.5">
            {[0, 1, 2].map((i) => (
              <motion.div
                key={i}
                className="w-2 h-2 rounded-full bg-blue-400"
                animate={{ y: [0, -4, 0] }}
                transition={{
                  duration: 0.6,
                  repeat: Infinity,
                  delay: i * 0.15,
                }}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function ConversationsPage() {
  const tenant = useAuthStore((s) => s.tenant);
  const industry = tenant?.industry ?? "healthcare";
  const cfg = INDUSTRY_CONFIG[industry];

  // Connect WebSocket for real-time messages
  useWebSocket(tenant?.id);

  const { data: convsData, isLoading: convsLoading } = useConversations();
  const conversations = convsData?.data ?? [];

  const [selectedId, setSelectedId] = useState<string>("");
  const { data: messages = [], isLoading: messagesLoading } = useMessages(selectedId);
  const sendMessage = useSendMessage(selectedId);
  const takeover = useTakeover(selectedId);
  const restoreAgent = useRestoreAgent(selectedId);

  const [searchQuery, setSearchQuery] = useState("");
  const [activeTab, setActiveTab] = useState<StatusTab>("all");
  const [newMessage, setNewMessage] = useState("");
  // Typing indicator is driven by WebSocket events; hidden by default
  const showTyping = false;

  const chatBodyRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const selectedConv = conversations.find((c) => c.id === selectedId) ?? null;
  const convMessages = messages.filter(
    (m) => m.conversation_id === selectedId
  );

  // Auto-scroll to bottom
  const scrollToBottom = useCallback(() => {
    if (chatBodyRef.current) {
      chatBodyRef.current.scrollTop = chatBodyRef.current.scrollHeight;
    }
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [convMessages, showTyping, scrollToBottom]);

  // Filter conversations
  const filtered = conversations.filter((c) => {
    const matchesSearch = c.contact_id
      .toLowerCase()
      .includes(searchQuery.toLowerCase());
    const matchesTab =
      activeTab === "all" || c.status === activeTab;
    return matchesSearch && matchesTab;
  });

  const getTabCount = (tab: StatusTab) =>
    tab === "all"
      ? conversations.length
      : conversations.filter((c) => c.status === tab).length;

  // Send human message
  const handleSend = () => {
    if (!newMessage.trim() || !selectedId) return;
    sendMessage.mutate({ content: newMessage });
    setNewMessage("");
  };

  return (
    <div
      className="flex overflow-hidden rounded-2xl border border-slate-700/50"
      style={{ height: "calc(100vh - 56px - 48px)" }}
    >
      {/* ── LEFT PANEL ──────────────────────────────────────────────────── */}
      <div
        className="w-[360px] flex-shrink-0 flex flex-col border-r border-slate-700/50"
        style={{ background: "rgba(30, 41, 59, 0.3)" }}
      >
        {/* Left header */}
        <div className="px-4 pt-4 pb-3 border-b border-slate-700/30 flex-shrink-0">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold text-white">
              Conversaciones
            </h2>
            <span
              className="text-xs font-bold px-2 py-0.5 rounded-full"
              style={{
                backgroundColor: cfg.colorHex + "20",
                color: cfg.colorHex,
              }}
            >
              {conversations.length}
            </span>
          </div>

          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-500 pointer-events-none" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Buscar contacto..."
              className="w-full pl-9 pr-3 py-2 bg-slate-800 border border-slate-700 text-white rounded-xl text-xs placeholder-slate-500 outline-none transition-colors"
            />
          </div>
        </div>

        {/* Status tabs */}
        <div className="flex px-4 pt-2 pb-0 border-b border-slate-700/30 flex-shrink-0 gap-0 overflow-x-auto">
          {STATUS_TABS.map((tab) => {
            const count = getTabCount(tab.id);
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-1 px-2.5 py-2.5 text-xs font-medium whitespace-nowrap transition-colors border-b-2 ${
                  isActive
                    ? "text-white"
                    : "text-slate-500 hover:text-slate-300 border-transparent"
                }`}
                style={
                  isActive
                    ? { borderBottomColor: cfg.colorHex, color: cfg.colorHex }
                    : { borderBottomColor: "transparent" }
                }
              >
                {tab.label}
                {count > 0 && (
                  <span
                    className={`text-xs px-1.5 py-0.5 rounded-full font-semibold ${
                      isActive
                        ? "bg-current/10"
                        : "bg-slate-700 text-slate-400"
                    }`}
                    style={
                      isActive
                        ? {
                            backgroundColor: cfg.colorHex + "20",
                            color: cfg.colorHex,
                          }
                        : undefined
                    }
                  >
                    {count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Conversation list */}
        <div className="flex-1 overflow-y-auto">
          {convsLoading ? (
            <div className="p-4 space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <CardSkeleton key={i} lines={3} />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-32 text-slate-500 text-xs text-center gap-1 px-4">
              <MessageSquare className="w-5 h-5 opacity-40" />
              Sin conversaciones
            </div>
          ) : (
            filtered.map((conv, i) => {
              const isSelected = conv.id === selectedId;
              return (
                <motion.button
                  key={conv.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.04 }}
                  onClick={() => setSelectedId(conv.id)}
                  className={`w-full flex gap-3 px-4 py-3.5 text-left transition-all border-l-2 ${
                    isSelected
                      ? "bg-slate-700/50"
                      : "hover:bg-slate-700/30 border-transparent"
                  }`}
                  style={
                    isSelected
                      ? { borderLeftColor: cfg.colorHex }
                      : undefined
                  }
                >
                  <ContactAvatar name={conv.contact_id} size="md" />

                  <div className="flex-1 min-w-0">
                    {/* Row 1 */}
                    <div className="flex items-center justify-between mb-0.5">
                      <span className="text-sm font-medium text-white truncate">
                        {conv.contact_id}
                      </span>
                      <span className="text-xs text-slate-500 ml-2 flex-shrink-0">
                        {formatTime(conv.last_message_at)}
                      </span>
                    </div>

                    {/* Agent badge */}
                    <div className="mt-1.5">
                      <span
                        className="text-xs px-2 py-0.5 rounded-full font-medium"
                        style={{
                          backgroundColor: cfg.colorHex + "15",
                          color: cfg.colorHex,
                        }}
                      >
                        {conv.current_agent}
                      </span>
                    </div>
                  </div>
                </motion.button>
              );
            })
          )}
        </div>
      </div>

      {/* ── RIGHT PANEL ─────────────────────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0" style={{ background: "#0F172A" }}>
        {!selectedConv ? (
          /* Empty state */
          <div className="flex-1 flex items-center justify-center">
            <EmptyState
              icon={<MessageSquare className="w-8 h-8" />}
              title="Seleccioná una conversación"
              description="Los mensajes aparecerán acá"
            />
          </div>
        ) : (
          <>
            {/* Conversation header */}
            <div className="h-16 flex-shrink-0 flex items-center gap-4 px-6 border-b border-slate-700/50">
              <ContactAvatar name={selectedConv.contact_id} size="md" />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-white">
                    {selectedConv.contact_id}
                  </span>
                  <StatusBadge status={selectedConv.status} />
                </div>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <Bot className="w-3 h-3 text-slate-500" />
                  <span className="text-xs text-slate-400">
                    {selectedConv.current_agent}
                  </span>
                </div>
              </div>

              {/* Action buttons */}
              <div className="flex items-center gap-2 flex-shrink-0">
                {selectedConv.status !== "human" ? (
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => takeover.mutate()}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium text-white transition-all"
                    style={{ backgroundColor: cfg.colorHex }}
                  >
                    <UserCheck className="w-3.5 h-3.5" />
                    Tomar control
                  </motion.button>
                ) : (
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => restoreAgent.mutate()}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-slate-700 text-slate-300 hover:bg-slate-600 hover:text-white transition-all border border-slate-600"
                  >
                    <Bot className="w-3.5 h-3.5" />
                    Ceder al bot
                  </motion.button>
                )}
                <button className="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 flex items-center justify-center text-slate-400 hover:text-white transition-colors">
                  <MoreHorizontal className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Chat body */}
            <div
              ref={chatBodyRef}
              className="flex-1 overflow-y-auto px-6 py-4 space-y-1"
            >
              {messagesLoading ? (
                <div className="space-y-3 py-4">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <CardSkeleton key={i} lines={2} />
                  ))}
                </div>
              ) : (
                convMessages.map((msg, i) => {
                  const isUser = msg.role === "user";
                  return (
                    <motion.div
                      key={msg.id}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.03 }}
                      className={`flex mb-3 ${isUser ? "justify-start" : "justify-end"}`}
                    >
                      <div
                        className={`flex flex-col ${isUser ? "items-start" : "items-end"} max-w-[70%]`}
                      >
                        {/* Bot icon for assistant */}
                        {!isUser && (
                          <div className="flex items-center gap-1 mb-1">
                            <Bot className="w-3 h-3 text-slate-500" />
                            <span className="text-xs text-slate-500">
                              {selectedConv.current_agent}
                            </span>
                          </div>
                        )}

                        {/* Bubble */}
                        <div
                          className={`px-4 py-2.5 rounded-2xl text-sm text-white leading-relaxed ${
                            isUser
                              ? "bg-slate-700 rounded-tl-sm"
                              : "rounded-tr-sm"
                          }`}
                          style={
                            !isUser
                              ? {
                                  backgroundColor: cfg.colorHex + "18",
                                  border: `1px solid ${cfg.colorHex}25`,
                                }
                              : undefined
                          }
                        >
                          {msg.content}
                        </div>

                        {/* Timestamp */}
                        <span className="text-xs text-slate-500 mt-1 px-1">
                          {formatMessageTime(msg.created_at)}
                        </span>
                      </div>
                    </motion.div>
                  );
                })
              )}

              {/* Typing indicator — shown when WebSocket signals agent is typing */}
              <AnimatePresence>
                {showTyping && (
                  <motion.div
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 8 }}
                  >
                    <TypingIndicator />
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Footer */}
            <div className="flex-shrink-0 border-t border-slate-700/50">
              {selectedConv.status === "human" ? (
                /* Human mode input */
                <div className="p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <User className="w-3.5 h-3.5 text-violet-400" />
                    <span className="text-xs font-medium text-violet-400">
                      Modo humano activo
                    </span>
                  </div>
                  <div className="flex gap-3">
                    <textarea
                      ref={textareaRef}
                      value={newMessage}
                      onChange={(e) => setNewMessage(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !e.shiftKey) {
                          e.preventDefault();
                          handleSend();
                        }
                      }}
                      rows={2}
                      placeholder="Escribí tu respuesta..."
                      className="flex-1 px-4 py-2.5 bg-slate-800 border border-slate-700 text-white rounded-xl text-sm placeholder-slate-500 outline-none resize-none transition-colors focus:border-violet-500"
                    />
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={handleSend}
                      disabled={!newMessage.trim() || sendMessage.isPending}
                      className="w-10 h-10 self-end rounded-xl flex items-center justify-center text-white disabled:opacity-40 transition-all"
                      style={{ backgroundColor: cfg.colorHex }}
                    >
                      <Send className="w-4 h-4" />
                    </motion.button>
                  </div>
                </div>
              ) : (
                /* Bot mode info bar */
                <div className="p-4">
                  <div
                    className="flex items-center gap-3 px-4 py-3 rounded-xl"
                    style={{
                      backgroundColor: cfg.colorHex + "10",
                      border: `1px solid ${cfg.colorHex}20`,
                    }}
                  >
                    <div
                      className="w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0"
                      style={{ backgroundColor: cfg.colorHex + "20" }}
                    >
                      <Zap className="w-4 h-4" style={{ color: cfg.colorHex }} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-white">
                        Atendido por{" "}
                        <span style={{ color: cfg.colorHex }}>
                          {selectedConv.current_agent}
                        </span>
                      </p>
                      <p className="text-xs text-slate-500">
                        El agente IA está manejando esta conversación
                      </p>
                    </div>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => takeover.mutate()}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium text-white flex-shrink-0"
                      style={{ backgroundColor: cfg.colorHex }}
                    >
                      <UserCheck className="w-3.5 h-3.5" />
                      Tomar control
                    </motion.button>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
