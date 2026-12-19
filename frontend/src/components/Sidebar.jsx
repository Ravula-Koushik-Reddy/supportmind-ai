import React, { useState } from "react";
import { Plus, Users, MessageSquare, UserPlus, X } from "lucide-react";

function milestoneBadge(num) {
  if (num >= 20) return { text: "Deep", cls: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30" };
  if (num >= 5) return { text: "Personal", cls: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30" };
  if (num === 1) return { text: "Generic", cls: "bg-slate-700/60 text-slate-300 border-slate-600" };
  return null;
}

function tierColor(tier) {
  if (tier === "Enterprise") return "bg-violet-500/15 text-violet-300 border-violet-500/30";
  if (tier === "Pro") return "bg-sky-500/15 text-sky-300 border-sky-500/30";
  return "bg-slate-700/60 text-slate-300 border-slate-600";
}

export default function Sidebar({
  customers,
  selectedCustomerId,
  onSelectCustomer,
  tickets,
  selectedTicketId,
  onSelectTicket,
  onNewTicket,
  onCreateCustomer,
}) {
  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [newName, setNewName] = useState("");
  const [newCompany, setNewCompany] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newTier, setNewTier] = useState("Pro");
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState("");

  async function handleAddCustomer(e) {
    e.preventDefault();
    setFormError("");
    setCreating(true);
    try {
      await onCreateCustomer({
        name: newName.trim(),
        company: newCompany.trim(),
        email: newEmail.trim(),
        plan_tier: newTier,
      });
      setNewName("");
      setNewCompany("");
      setNewEmail("");
      setShowAddCustomer(false);
    } catch (err) {
      setFormError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <aside className="w-72 shrink-0 border-r border-slate-800 bg-slate-900/60 flex flex-col min-h-0">
      {/* Customers Section */}
      <div className="p-3 border-b border-slate-800">
        <div className="flex items-center justify-between mb-2">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <Users className="h-3.5 w-3.5" />
            Customers ({customers.length})
          </span>
          <button
            type="button"
            onClick={() => setShowAddCustomer((v) => !v)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-200 hover:bg-slate-700 transition"
          >
            {showAddCustomer ? <X className="h-3 w-3" /> : <UserPlus className="h-3 w-3" />}
            {showAddCustomer ? "Close" : "Add"}
          </button>
        </div>

        {showAddCustomer && (
          <form
            onSubmit={handleAddCustomer}
            className="mb-3 space-y-2 rounded-lg border border-slate-700 bg-slate-950/90 p-2.5"
          >
            <input
              required
              placeholder="Full name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
            <input
              required
              placeholder="Company"
              value={newCompany}
              onChange={(e) => setNewCompany(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
            <input
              required
              type="email"
              placeholder="Email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
            <select
              value={newTier}
              onChange={(e) => setNewTier(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
            >
              <option value="Starter">Starter</option>
              <option value="Pro">Pro</option>
              <option value="Enterprise">Enterprise</option>
            </select>
            {formError && <p className="text-[11px] text-rose-400">{formError}</p>}
            <button
              type="submit"
              disabled={creating}
              className="w-full rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 py-1 text-xs font-medium text-white transition"
            >
              {creating ? "Creating..." : "Create Customer"}
            </button>
          </form>
        )}

        <div className="space-y-1 max-h-56 overflow-y-auto pr-1">
          {customers.length === 0 ? (
            <p className="text-xs text-slate-500 py-3 text-center">
              No customers yet. Click Add above or run seed_demo.py.
            </p>
          ) : (
            customers.map((c) => {
              const active = c.id === selectedCustomerId;
              const initials = c.name
                .split(" ")
                .map((p) => p[0])
                .join("")
                .slice(0, 2)
                .toUpperCase();
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => onSelectCustomer(c.id)}
                  className={`w-full text-left rounded-lg border px-2.5 py-2 transition flex items-center gap-2.5 ${
                    active
                      ? "border-indigo-500/50 bg-indigo-500/15"
                      : "border-transparent hover:bg-slate-800/70"
                  }`}
                >
                  <div
                    className={`h-8 w-8 shrink-0 rounded-full flex items-center justify-center text-[11px] font-semibold ${
                      active ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {initials}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-1">
                      <span className="truncate text-xs font-medium text-slate-100">
                        {c.name}
                      </span>
                      <span className="shrink-0 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-mono text-cyan-300">
                        #{c.interaction_count || 0}
                      </span>
                    </div>
                    <div className="flex items-center justify-between gap-1 mt-0.5">
                      <span className="truncate text-[11px] text-slate-400">{c.company}</span>
                      <span
                        className={`shrink-0 rounded border px-1 py-0 text-[9px] font-medium ${tierColor(
                          c.plan_tier
                        )}`}
                      >
                        {c.plan_tier}
                      </span>
                    </div>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Tickets / Sessions Section */}
      <div className="flex-1 min-h-0 flex flex-col p-3">
        <div className="flex items-center justify-between mb-2">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <MessageSquare className="h-3.5 w-3.5" />
            Sessions ({tickets.length})
          </span>
          <button
            type="button"
            disabled={!selectedCustomerId}
            onClick={onNewTicket}
            className="inline-flex items-center gap-1 rounded-md bg-cyan-600/20 border border-cyan-500/40 px-2 py-0.5 text-[11px] font-medium text-cyan-300 hover:bg-cyan-600/30 disabled:opacity-40 transition"
          >
            <Plus className="h-3 w-3" />
            New Session
          </button>
        </div>

        <div className="flex-1 overflow-y-auto space-y-1 pr-1">
          {tickets.length === 0 ? (
            <p className="text-xs text-slate-500 py-4 text-center">
              {selectedCustomerId
                ? "No sessions yet. Click + New Session."
                : "Select a customer to view sessions."}
            </p>
          ) : (
            tickets.map((t) => {
              const active = t.id === selectedTicketId;
              const badge = milestoneBadge(t.interaction_number);
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => onSelectTicket(t.id)}
                  className={`w-full text-left rounded-lg border px-2.5 py-2 transition ${
                    active
                      ? "border-cyan-500/40 bg-cyan-500/10"
                      : "border-transparent hover:bg-slate-800/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1.5">
                    <span className="text-[10px] font-mono text-slate-400">
                      #{t.interaction_number}
                    </span>
                    <div className="flex items-center gap-1">
                      {badge && (
                        <span
                          className={`rounded border px-1.5 py-0 text-[9px] font-medium ${badge.cls}`}
                        >
                          {badge.text}
                        </span>
                      )}
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${
                          t.status === "resolved"
                            ? "bg-emerald-400"
                            : t.status === "escalated"
                            ? "bg-amber-400"
                            : "bg-sky-400"
                        }`}
                        title={t.status}
                      />
                    </div>
                  </div>
                  <p className="mt-1 truncate text-xs font-medium text-slate-200">
                    {t.subject}
                  </p>
                  <p className="text-[10px] text-slate-500 capitalize mt-0.5">
                    {t.category} · {t.status}
                  </p>
                </button>
              );
            })
          )}
        </div>
      </div>
    </aside>
  );
}
