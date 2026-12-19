import React, { useState } from "react";
import {
  Activity,
  Brain,
  Clock,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  AlertTriangle,
  Loader2,
} from "lucide-react";

function opBadge(op) {
  switch (op) {
    case "recall":
      return "bg-cyan-500/15 text-cyan-300 border-cyan-500/30";
    case "retain":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    case "reflect":
      return "bg-violet-500/15 text-violet-300 border-violet-500/30";
    case "delete":
      return "bg-rose-500/15 text-rose-300 border-rose-500/30";
    default:
      return "bg-slate-700/60 text-slate-300 border-slate-600";
  }
}

function statusDot(status) {
  if (status === "ok") return "bg-emerald-400";
  if (status === "skipped") return "bg-slate-500";
  return "bg-rose-400";
}

function formatTime(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleString([], {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export default function MemoryPanel({
  customer,
  activityLogs,
  selectedRecalled,
  storedMemories,
  loadingMemories,
  reflectResult,
  reflecting,
  onLoadMemories,
  onSearchMemories,
  onReflectMemories,
  onDeleteMemories,
}) {
  const [tab, setTab] = useState("activity");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [panelError, setPanelError] = useState("");

  async function handleSearch(e) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setPanelError("");
    setSearching(true);
    try {
      const res = await onSearchMemories(searchQuery.trim());
      setSearchResults(res.results || []);
    } catch (err) {
      setPanelError(err.message);
    } finally {
      setSearching(false);
    }
  }

  async function handleConfirmDelete() {
    setPanelError("");
    setDeleting(true);
    try {
      await onDeleteMemories();
      setSearchResults(null);
      setConfirmDelete(false);
    } catch (err) {
      setPanelError(err.message);
    } finally {
      setDeleting(false);
    }
  }

  if (!customer) {
    return (
      <aside className="w-96 shrink-0 border-l border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-500">
        Memory Inspector will appear when you select a customer.
      </aside>
    );
  }

  return (
    <aside className="w-96 shrink-0 border-l border-slate-800 bg-slate-900/60 flex flex-col min-h-0">
      {/* Header Tabs */}
      <div className="p-2.5 border-b border-slate-800 flex items-center gap-1">
        {[
          { id: "activity", label: "Activity Log", icon: Activity },
          { id: "used", label: `Used (${selectedRecalled.length})`, icon: Brain },
          { id: "timeline", label: "Memories", icon: Clock },
        ].map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 text-[11px] font-medium transition ${
                active
                  ? "bg-slate-800 text-cyan-300 border border-slate-700"
                  : "text-slate-400 hover:text-slate-200 border border-transparent"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {panelError && (
        <div className="mx-3 mt-2 rounded-lg border border-rose-500/40 bg-rose-500/10 px-2.5 py-1.5 text-[11px] text-rose-200 flex items-center gap-1.5">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
          <span className="truncate">{panelError}</span>
        </div>
      )}

      {/* Tab Body */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5 min-h-0">
        {tab === "activity" && (
          <>
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Live Hindsight Activity
              </span>
              <span className="font-mono text-[10px] text-slate-500">
                {customer.hindsight_bank_id}
              </span>
            </div>

            {activityLogs.length === 0 ? (
              <p className="rounded-xl border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
                No Hindsight calls recorded yet for this customer. Send a message with Memory ON to
                watch live retain & recall logs appear here.
              </p>
            ) : (
              activityLogs.map((log) => (
                <div
                  key={log.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/90 p-2.5 space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <span className={`h-1.5 w-1.5 rounded-full ${statusDot(log.status)}`} />
                      <span
                        className={`rounded border px-1.5 py-0 font-mono text-[10px] uppercase font-semibold ${opBadge(
                          log.operation
                        )}`}
                      >
                        {log.operation}
                      </span>
                      <span className="text-[10px] text-slate-400 uppercase">{log.status}</span>
                    </div>
                    <div className="flex items-center gap-2 font-mono text-[10px] text-slate-400">
                      {log.item_count !== null && log.item_count !== undefined && (
                        <span>{log.item_count} items</span>
                      )}
                      {log.latency_ms !== null && log.latency_ms !== undefined && (
                        <span className="text-cyan-400">{log.latency_ms}ms</span>
                      )}
                    </div>
                  </div>
                  {log.payload_preview && (
                    <p className="text-[11px] text-slate-300 leading-snug line-clamp-3">
                      {log.payload_preview}
                    </p>
                  )}
                  {log.error_message && (
                    <p className="text-[10px] text-rose-400 leading-snug">
                      {log.error_message}
                    </p>
                  )}
                  <p className="text-[10px] text-slate-600">{formatTime(log.created_at)}</p>
                </div>
              ))
            )}
          </>
        )}

        {tab === "used" && (
          <>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Memories Used In Selected Reply
            </p>
            {selectedRecalled.length === 0 ? (
              <p className="rounded-xl border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
                Click the <strong className="text-cyan-300">Recalled</strong> chip on an agent
                message (or send one with Memory ON) to inspect exact facts fed to the LLM.
              </p>
            ) : (
              selectedRecalled.map((mem, idx) => (
                <div
                  key={mem.id || idx}
                  className="rounded-xl border border-cyan-500/25 bg-slate-950/90 p-2.5 space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[10px] uppercase text-cyan-300">
                      {mem.type || "fact"}
                    </span>
                    <span className="text-[10px] text-slate-500">
                      {formatTime(mem.mentioned_at || mem.occurred_start)}
                    </span>
                  </div>
                  <p className="text-xs text-slate-200 leading-relaxed">{mem.text}</p>
                </div>
              ))
            )}
          </>
        )}

        {tab === "timeline" && (
          <>
            {/* Live Recall Search */}
            <form onSubmit={handleSearch} className="flex gap-1.5">
              <div className="relative flex-1">
                <Search className="h-3.5 w-3.5 text-slate-500 absolute left-2.5 top-2" />
                <input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Test live recall query..."
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-8 pr-2.5 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={searching || !searchQuery.trim()}
                className="rounded-lg bg-cyan-600/20 border border-cyan-500/40 px-2.5 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-600/30 disabled:opacity-40"
              >
                {searching ? "..." : "Recall"}
              </button>
            </form>

            {searchResults && (
              <div className="rounded-xl border border-cyan-500/30 bg-cyan-950/20 p-2.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold uppercase text-cyan-300">
                    Recall Results ({searchResults.length})
                  </span>
                  <button
                    type="button"
                    onClick={() => setSearchResults(null)}
                    className="text-[10px] text-slate-400 hover:text-white"
                  >
                    Clear
                  </button>
                </div>
                {searchResults.length === 0 ? (
                  <p className="text-[11px] text-slate-400">No matching memories found.</p>
                ) : (
                  searchResults.map((r, i) => (
                    <p key={r.id || i} className="text-[11px] text-slate-200">
                      <span className="mr-1 font-mono text-[9px] uppercase text-cyan-400">
                        [{r.type}]
                      </span>
                      {r.text}
                    </p>
                  ))
                )}
              </div>
            )}

            {/* Action Buttons: Manual Load & On-Demand Reflect */}
            <div className="flex gap-1.5">
              <button
                type="button"
                onClick={async () => {
                  setPanelError("");
                  try {
                    await onLoadMemories();
                  } catch (err) {
                    setPanelError(err.message);
                  }
                }}
                disabled={loadingMemories}
                className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loadingMemories ? "animate-spin" : ""}`} />
                Load Memories
              </button>
              <button
                type="button"
                onClick={async () => {
                  setPanelError("");
                  try {
                    await onReflectMemories();
                  } catch (err) {
                    setPanelError(err.message);
                  }
                }}
                disabled={reflecting}
                className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-violet-500/40 bg-violet-500/15 py-1.5 text-xs font-medium text-violet-200 hover:bg-violet-500/25 disabled:opacity-50"
              >
                {reflecting ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5" />
                )}
                AI Brief
              </button>
            </div>

            {reflectResult && (
              <div className="rounded-xl border border-violet-500/35 bg-violet-950/20 p-3 space-y-1">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-violet-300">
                  Hindsight Reflect Brief ({reflectResult.latency_ms}ms)
                </p>
                <p className="text-xs text-slate-200 whitespace-pre-wrap leading-relaxed">
                  {reflectResult.text}
                </p>
              </div>
            )}

            {/* Stored Timeline */}
            <div className="space-y-2 pt-1">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Stored Timeline ({storedMemories.length})
              </p>
              {storedMemories.length === 0 ? (
                <p className="text-[11px] text-slate-500">
                  Click <strong className="text-slate-300">Load Memories</strong> to fetch this
                  customer&apos;s Hindsight bank (on-demand to conserve credits).
                </p>
              ) : (
                storedMemories.map((mem) => (
                  <div
                    key={mem.id}
                    className="relative border-l-2 border-slate-700 pl-3 py-1 space-y-0.5"
                  >
                    <span className="absolute -left-[5px] top-2.5 h-2 w-2 rounded-full bg-cyan-400" />
                    <div className="flex items-center justify-between gap-2 text-[10px]">
                      <span className="font-mono uppercase text-cyan-300">
                        {mem.type || "fact"}
                      </span>
                      <span className="text-slate-500">
                        {formatTime(mem.mentioned_at || mem.date)}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-200 leading-snug">{mem.text}</p>
                  </div>
                ))
              )}
            </div>
          </>
        )}
      </div>

      {/* Footer: Forget Customer Memories */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/60">
        {!confirmDelete ? (
          <button
            type="button"
            onClick={() => setConfirmDelete(true)}
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-500/10 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/20 transition"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Forget Customer Memories
          </button>
        ) : (
          <div className="rounded-lg border border-rose-500/50 bg-rose-950/40 p-2.5 space-y-2">
            <p className="text-[11px] text-rose-200">
              Permanently delete Hindsight bank{" "}
              <span className="font-mono">{customer.hindsight_bank_id}</span>?
            </p>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={deleting}
                onClick={handleConfirmDelete}
                className="flex-1 rounded bg-rose-600 hover:bg-rose-500 py-1 text-xs font-medium text-white disabled:opacity-50"
              >
                {deleting ? "Deleting..." : "Confirm Delete"}
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="flex-1 rounded border border-slate-700 bg-slate-800 py-1 text-xs text-slate-300 hover:bg-slate-700"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
