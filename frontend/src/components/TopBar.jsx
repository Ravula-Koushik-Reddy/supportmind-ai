import React from "react";
import { Brain, Cpu, ShieldCheck, ShieldOff, Database } from "lucide-react";

export default function TopBar({ health, memoryMode, onChangeMemoryMode }) {
  const hindsightOk = health?.hindsight_configured && health?.status === "ok";
  const groqOk = health?.groq_configured;

  return (
    <header className="h-14 shrink-0 border-b border-slate-800 bg-slate-900/90 px-4 flex items-center justify-between gap-4 backdrop-blur">
      {/* Brand */}
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-indigo-500 to-cyan-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
          <Brain className="h-4.5 w-4.5 text-white" />
        </div>
        <div className="leading-tight">
          <h1 className="text-sm font-semibold tracking-tight text-white">
            SupportMind <span className="text-cyan-400">AI</span>
          </h1>
          <p className="text-[11px] text-slate-400">Persistent Memory Support Console</p>
        </div>
      </div>

      {/* Live Status Pills */}
      <div className="hidden md:flex items-center gap-2 text-xs">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
            hindsightOk
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
              : "border-rose-500/30 bg-rose-500/10 text-rose-300"
          }`}
          title={health?.hindsight_base_url || "Hindsight Cloud"}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              hindsightOk ? "bg-emerald-400 animate-pulse" : "bg-rose-400"
            }`}
          />
          <Database className="h-3.5 w-3.5" />
          Hindsight: {hindsightOk ? "Ready" : "Unavailable"}
        </span>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
            groqOk
              ? "border-indigo-500/30 bg-indigo-500/10 text-indigo-300"
              : "border-amber-500/30 bg-amber-500/10 text-amber-300"
          }`}
        >
          <Cpu className="h-3.5 w-3.5" />
          {health?.primary_model || "Groq LLM"}
        </span>
      </div>

      {/* Memory Mode Toggle (Stateless vs Persistent) */}
      <div className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 p-1">
        <button
          type="button"
          onClick={() => onChangeMemoryMode("on")}
          className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition ${
            memoryMode === "on"
              ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
              : "text-slate-400 hover:text-slate-200 border border-transparent"
          }`}
        >
          <ShieldCheck className="h-3.5 w-3.5" />
          Memory ON
        </button>
        <button
          type="button"
          onClick={() => onChangeMemoryMode("off")}
          className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition ${
            memoryMode === "off"
              ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
              : "text-slate-400 hover:text-slate-200 border border-transparent"
          }`}
        >
          <ShieldOff className="h-3.5 w-3.5" />
          Memory OFF
        </button>
      </div>
    </header>
  );
}
