import React from "react";
import { Loader2 } from "lucide-react";

export default function LoadingSpinner({ fullScreen = false, label = "Loading..." }) {
  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 ${
        fullScreen ? "min-h-screen bg-navy-950" : "py-14"
      }`}
    >
      <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-tr from-blue-600/20 to-purple-600/20 ring-1 ring-indigo-500/30">
        <Loader2 className="h-6 w-6 animate-spin text-blue-400" />
      </div>
      <p className="text-sm font-medium text-slate-400">{label}</p>
    </div>
  );
}
