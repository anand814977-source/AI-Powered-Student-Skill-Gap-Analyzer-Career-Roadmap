import React from "react";

export default function StatusBadge({ status, label }) {
  const styles = {
    READY: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    GENERATED: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    CONNECTED: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    strong: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    completed: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    moderate: "border-blue-500/40 bg-blue-500/15 text-blue-300",
    in_progress: "border-blue-500/40 bg-blue-500/15 text-blue-300",
    NOT_CONFIGURED: "border-amber-500/40 bg-amber-500/15 text-amber-300",
    weak: "border-amber-500/40 bg-amber-500/15 text-amber-300",
    pending: "border-slate-600 bg-slate-800 text-slate-300",
    missing: "border-rose-500/40 bg-rose-500/15 text-rose-300",
    ERROR: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  };

  const cls = styles[status] || "border-slate-700 bg-slate-800/80 text-slate-300";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {label || status}
    </span>
  );
}
