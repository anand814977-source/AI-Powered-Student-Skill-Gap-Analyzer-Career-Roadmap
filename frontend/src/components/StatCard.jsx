import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, accent = "blue" }) {
  const accents = {
    blue: "from-blue-500/20 to-cyan-500/10 text-blue-400 ring-blue-500/30",
    purple: "from-purple-500/20 to-indigo-500/10 text-purple-400 ring-purple-500/30",
    emerald: "from-emerald-500/20 to-teal-500/10 text-emerald-400 ring-emerald-500/30",
    amber: "from-amber-500/20 to-orange-500/10 text-amber-400 ring-amber-500/30",
    rose: "from-rose-500/20 to-pink-500/10 text-rose-400 ring-rose-500/30",
  };

  return (
    <div className="glass-card p-5 transition duration-200 hover:border-indigo-500/40">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-white">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
        </div>
        {Icon && (
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ring-1 ${
              accents[accent] || accents.blue
            }`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
