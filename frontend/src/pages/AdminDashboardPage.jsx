import React, { useEffect, useState } from "react";
import { Users, ClipboardCheck, Briefcase, BookOpen, Cpu } from "lucide-react";
import { adminAPI, aiAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";

export default function AdminDashboardPage() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [sysStatus, setSysStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([adminAPI.dashboard(), aiAPI.status().catch(() => ({ data: null }))])
      .then(([dashRes, statusRes]) => {
        setData(dashRes.data);
        setSysStatus(statusRes.data);
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [toast]);

  if (loading) return <LoadingSpinner label="Loading platform analytics..." />;
  if (!data) return <div className="glass-card p-8 text-center text-slate-300">Unable to load admin metrics.</div>;

  const { metrics, category_analytics } = data;

  return (
    <div className="space-y-6">
      <div className="glass-card p-6">
        <h1 className="text-2xl font-bold text-white">Administrator Analytics Dashboard</h1>
        <p className="mt-1 text-sm text-slate-400">
          Real-time platform telemetry across registered students, assessments, careers, and AI integrations.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Registered Students" value={metrics.total_students} icon={Users} accent="blue" />
        <StatCard
          title="Total Assessments"
          value={metrics.total_assessments}
          subtitle={`Avg score: ${metrics.average_assessment_score}%`}
          icon={ClipboardCheck}
          accent="emerald"
        />
        <StatCard title="Career Roles" value={metrics.total_careers} icon={Briefcase} accent="purple" />
        <StatCard
          title="Resources & AI Logs"
          value={`${metrics.total_resources} / ${metrics.total_ai_logs}`}
          subtitle="Resources / AI events"
          icon={BookOpen}
          accent="amber"
        />
      </div>

      {sysStatus && (
        <div className="glass-card p-6">
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-white">
            <Cpu className="h-4 w-4 text-blue-400" /> System &amp; Integration Health
          </h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4">
              <p className="text-xs text-slate-400">MongoDB Atlas</p>
              <div className="mt-2">
                <StatusBadge status={sysStatus.database?.status} />
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4">
              <p className="text-xs text-slate-400">Google Gemini API</p>
              <div className="mt-2">
                <StatusBadge status={sysStatus.gemini?.status} />
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4">
              <p className="text-xs text-slate-400">n8n Webhooks</p>
              <div className="mt-2">
                <StatusBadge status={sysStatus.n8n?.status} />
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-navy-900/80 p-4">
              <p className="text-xs text-slate-400">OpenClaw Workflow</p>
              <div className="mt-2">
                <StatusBadge status={sysStatus.openclaw?.status} />
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="glass-card overflow-hidden">
        <div className="border-b border-slate-800 px-6 py-4">
          <h2 className="text-base font-semibold text-white">Assessment Analytics by Category</h2>
        </div>
        {!category_analytics?.length ? (
          <p className="p-6 text-sm text-slate-400">No student assessments recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-navy-900/80 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-6 py-3">Category</th>
                  <th className="px-6 py-3">Attempts</th>
                  <th className="px-6 py-3">Average Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {category_analytics.map((row) => (
                  <tr key={row.category}>
                    <td className="px-6 py-3 font-medium text-white">{row.category}</td>
                    <td className="px-6 py-3 text-slate-300">{row.attempts}</td>
                    <td className="px-6 py-3 font-semibold text-blue-400">{row.average_score}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
