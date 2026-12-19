import React from "react";
import { Sparkles } from "lucide-react";

const STAGES = [
  { label: "#1 Generic", min: 1, desc: "Learns issue & env" },
  { label: "#5 Personalized", min: 5, desc: "Knows setup & style" },
  { label: "#20+ Deep Context", min: 20, desc: "Skips failed fixes" },
];

export default function LearningCurveBar({ interactionCount = 0, memoryMode }) {
  return (
    <div className="border-b border-slate-800/80 bg-slate-900/50 px-4 py-2 flex items-center justify-between gap-3">
      <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-300 shrink-0">
        <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
        <span>Learning Curve</span>
        <span className="ml-1 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
          #{interactionCount || 0}
        </span>
      </div>

      <div className="flex items-center gap-2 overflow-x-auto">
        {STAGES.map((stage) => {
          const reached = memoryMode === "on" && interactionCount >= stage.min;
          return (
            <div
              key={stage.label}
              className={`flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] whitespace-nowrap transition ${
                reached
                  ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                  : "border-slate-800 bg-slate-950/60 text-slate-500"
              }`}
              title={stage.desc}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  reached ? "bg-cyan-400" : "bg-slate-600"
                }`}
              />
              <span className="font-medium">{stage.label}</span>
            </div>
          );
        })}
      </div>

      {memoryMode === "off" && (
        <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300 whitespace-nowrap">
          Stateless Baseline
        </span>
      )}
    </div>
  );
}
