import React, { useEffect, useRef, useState } from "react";
import {
  Send,
  Brain,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  Wrench,
  ChevronDown,
  ChevronUp,
  Loader2,
  Database,
  Flag,
} from "lucide-react";
import LearningCurveBar from "./LearningCurveBar.jsx";

function AgentMessageCard({ message, onInspectMemories }) {
  const [expanded, setExpanded] = useState(false);
  const recalled = message.recalled || [];
  const tools = message.tool_calls || [];
  const hasFailedWarning = recalled.some((m) => {
    const t = (m.text || "").toLowerCase();
    return (
      t.includes("failed") ||
      t.includes("did not resolve") ||
      t.includes("did not work") ||
      t.includes("no effect")
    );
  });
  const usedFallback = tools.some((t) => t.mode === "fallback_triggered" || t.mode === "bad_request_retry");

  return (
    <div className="flex flex-col items-start gap-1.5 max-w-[88%]">
      <div className="flex items-center gap-2 text-[11px] text-slate-400">
        <span className="font-semibold text-cyan-300">SupportMind AI</span>
        {message.model_used && (
          <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
            {message.model_used}
          </span>
        )}
        {message.memory_mode === "off" && (
          <span className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] text-amber-300">
            Stateless
          </span>
        )}
      </div>

      <div className="rounded-2xl rounded-tl-sm border border-slate-700/80 bg-slate-900 px-4 py-3 text-sm text-slate-100 whitespace-pre-wrap leading-relaxed shadow-sm">
        {message.content}
      </div>

      {/* Memory Trace Chips */}
      <div className="flex flex-wrap items-center gap-1.5">
        {message.memory_mode === "on" && (
          <button
            type="button"
            onClick={() => {
              setExpanded((v) => !v);
              onInspectMemories?.(recalled);
            }}
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-medium transition ${
              recalled.length > 0
                ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200 hover:bg-cyan-500/25"
                : "border-slate-700 bg-slate-900 text-slate-400"
            }`}
          >
            <Brain className="h-3 w-3" />
            Recalled ({recalled.length})
            {recalled.length > 0 &&
              (expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />)}
          </button>
        )}

        {hasFailedWarning && (
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-[10px] font-medium text-amber-200">
            <AlertTriangle className="h-3 w-3" />
            Avoided Failed Fix
          </span>
        )}

        {message.retained_flag && (
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-medium text-emerald-200">
            <CheckCircle2 className="h-3 w-3" />
            Retained
          </span>
        )}

        {message.redacted_flag && (
          <span className="inline-flex items-center gap-1 rounded-full border border-violet-500/40 bg-violet-500/15 px-2 py-0.5 text-[10px] font-medium text-violet-200">
            <ShieldAlert className="h-3 w-3" />
            PII Scrubbed
          </span>
        )}

        {tools.length > 0 && (
          <span className="inline-flex items-center gap-1 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[10px] font-medium text-indigo-200">
            <Wrench className="h-3 w-3" />
            {usedFallback ? "Tool Fallback Used" : `Tools (${tools.length})`}
          </span>
        )}
      </div>

      {/* Expandable Recalled Details */}
      {expanded && recalled.length > 0 && (
        <div className="mt-1 w-full rounded-xl border border-cyan-500/25 bg-slate-950/90 p-2.5 space-y-1.5">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-cyan-400">
            Memories Recalled From Hindsight
          </p>
          {recalled.map((mem, idx) => (
            <div
              key={mem.id || idx}
              className="rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5 text-[11px] text-slate-200"
            >
              <span className="mr-1.5 rounded bg-cyan-500/15 px-1 py-0.5 font-mono text-[9px] uppercase text-cyan-300">
                {mem.type || "fact"}
              </span>
              {mem.text}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ChatWindow({
  customer,
  ticket,
  messages,
  memoryMode,
  sending,
  errorBanner,
  onClearError,
  onSendMessage,
  onResolveTicket,
  onInspectMemories,
}) {
  const [input, setInput] = useState("");
  const [outcomeHint, setOutcomeHint] = useState("");
  const [showOutcomeBar, setShowOutcomeBar] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  async function handleSubmit(e) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    setInput("");
    const hint = outcomeHint.trim() || undefined;
    setOutcomeHint("");
    await onSendMessage(trimmed, hint);
  }

  if (!customer || !ticket) {
    return (
      <main className="flex-1 flex flex-col items-center justify-center bg-slate-950 px-6 text-center">
        <div className="h-12 w-12 rounded-2xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center mb-3">
          <Brain className="h-6 w-6 text-indigo-400" />
        </div>
        <h2 className="text-base font-semibold text-slate-100">
          Select a customer and session
        </h2>
        <p className="mt-1 max-w-sm text-xs text-slate-400">
          Pick a customer on the left or click <strong className="text-slate-200">New Session</strong>{" "}
          to test live Hindsight retain, recall, and cross-session memory.
        </p>
      </main>
    );
  }

  return (
    <main className="flex-1 min-w-0 flex flex-col bg-slate-950 min-h-0">
      {/* Customer Profile Header */}
      <div className="border-b border-slate-800 bg-slate-900/70 px-4 py-3 flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="text-sm font-semibold text-white truncate">{customer.name}</h2>
            <span className="text-xs text-slate-400">{customer.company}</span>
            <span className="inline-flex items-center gap-1 rounded-full border border-slate-700 bg-slate-950 px-2 py-0.5 font-mono text-[10px] text-cyan-300">
              <Database className="h-3 w-3" />
              bank: {customer.hindsight_bank_id}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 truncate mt-0.5">
            {ticket.subject} · {customer.email} · {customer.plan_tier}
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowOutcomeBar((v) => !v)}
          className="shrink-0 inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 transition"
        >
          <Flag className="h-3.5 w-3.5 text-emerald-400" />
          Mark Outcome
        </button>
      </div>

      {/* Learning Curve Progress Strip */}
      <LearningCurveBar
        interactionCount={ticket.interaction_number}
        memoryMode={memoryMode}
      />

      {/* Optional Resolve / Outcome Bar */}
      {showOutcomeBar && (
        <div className="border-b border-slate-800 bg-slate-900/90 px-4 py-2.5 flex flex-wrap items-center gap-2 text-xs">
          <span className="text-slate-300 font-medium">Record resolution to Hindsight:</span>
          <button
            type="button"
            onClick={() => {
              onResolveTicket(
                "resolved",
                "worked",
                `Operator marked the resolution as successful for "${ticket.subject}". Customer confirmation not independently recorded.`
              );
              setShowOutcomeBar(false);
            }}
            className="rounded-md border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-emerald-200 hover:bg-emerald-500/25"
          >
            Fix Worked
          </button>
          <button
            type="button"
            onClick={() => {
              onResolveTicket(
                "open",
                "failed",
                `Operator marked the suggested troubleshooting as failed for "${ticket.subject}".`
              );
              setShowOutcomeBar(false);
            }}
            className="rounded-md border border-amber-500/40 bg-amber-500/15 px-2.5 py-1 text-amber-200 hover:bg-amber-500/25"
          >
            Fix Failed
          </button>
          <button
            type="button"
            onClick={() => {
              onResolveTicket(
                "escalated",
                "escalated",
                `Escalated "${ticket.subject}" to senior engineering for follow-up.`
              );
              setShowOutcomeBar(false);
            }}
            className="rounded-md border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-rose-200 hover:bg-rose-500/25"
          >
            Escalate
          </button>
        </div>
      )}

      {/* Transparent Error Banner (never fakes memory) */}
      {errorBanner && (
        <div className="mx-4 mt-3 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{errorBanner}</span>
          </div>
          <button
            type="button"
            onClick={onClearError}
            className="text-[11px] underline text-rose-300 hover:text-white"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/30 p-6 text-center text-xs text-slate-400">
            Start typing below. When <strong className="text-emerald-300">Memory ON</strong>,
            SupportMind recalls from Hindsight bank{" "}
            <span className="font-mono text-cyan-300">{customer.hindsight_bank_id}</span>{" "}
            before answering.
          </div>
        ) : (
          messages.map((msg) =>
            msg.role === "customer" ? (
              <div key={msg.id} className="flex flex-col items-end gap-1">
                <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
                  {msg.redacted_flag && (
                    <span className="inline-flex items-center gap-1 rounded bg-violet-500/15 px-1.5 py-0.5 text-[9px] text-violet-300">
                      <ShieldAlert className="h-2.5 w-2.5" />
                      Redacted
                    </span>
                  )}
                  <span>{customer.name}</span>
                </div>
                <div className="max-w-[82%] rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-2.5 text-sm text-white whitespace-pre-wrap leading-relaxed shadow-sm">
                  {msg.content}
                </div>
              </div>
            ) : (
              <AgentMessageCard
                key={msg.id}
                message={msg}
                onInspectMemories={onInspectMemories}
              />
            )
          )
        )}

        {sending && (
          <div className="inline-flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-cyan-300">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            {memoryMode === "on"
              ? "Recalling Hindsight memory & thinking..."
              : "Generating stateless reply..."}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Composer */}
      <form
        onSubmit={handleSubmit}
        className="border-t border-slate-800 bg-slate-900/70 p-3 space-y-2"
      >
        <div className="flex items-center gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              memoryMode === "on"
                ? `Message as ${customer.name} (e.g. "INV-2026-5018 is stuck again")...`
                : "Test stateless baseline reply (Memory OFF)..."
            }
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 px-4 py-2.5 text-sm font-medium text-white transition"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </div>
        <div className="flex items-center justify-between gap-3">
          <input
            value={outcomeHint}
            onChange={(e) => setOutcomeHint(e.target.value)}
            placeholder="Optional outcome tag to retain (e.g. clearing cookies failed; hotspot worked)"
            className="flex-1 rounded-lg border border-slate-800 bg-slate-950/70 px-2.5 py-1 text-[11px] text-slate-300 placeholder-slate-600 focus:border-indigo-500 focus:outline-none"
          />
          <span className="text-[10px] text-slate-500 whitespace-nowrap">
            PII scrubbed before Hindsight retain
          </span>
        </div>
      </form>
    </main>
  );
}
