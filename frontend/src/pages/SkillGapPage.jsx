import React, { useEffect, useState } from "react";
import { Target, Sparkles, Loader2, BookOpen } from "lucide-react";
import { careerAPI, extractErrorMessage, skillGapAPI } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";
import { SkillRadarChart } from "../charts/DashboardCharts";

export default function SkillGapPage() {
  const toast = useToast();
  const [careers, setCareers] = useState([]);
  const [selectedCareerId, setSelectedCareerId] = useState("");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    Promise.all([careerAPI.list(), skillGapAPI.getReports()])
      .then(([cRes, rRes]) => {
        const list = cRes.data.careers || [];
        setCareers(list);
        if (rRes.data.latest) {
          setReport(rRes.data.latest);
          setSelectedCareerId(rRes.data.latest.career_id);
        } else if (list.length) {
          setSelectedCareerId(list[0].id);
        }
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [toast]);

  const handleAnalyze = async () => {
    if (!selectedCareerId) return;
    setAnalyzing(true);
    try {
      const { data } = await skillGapAPI.analyze({
        career_id: selectedCareerId,
        include_ai_explanation: true,
      });
      setReport(data);
      toast.success(`Skill gap report computed for ${data.career_title}.`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading skill gap analyzer..." />;

  const radarData = (report?.comparisons || []).map((c) => ({
    skill: c.skill,
    current: c.current_level,
    required: c.required_level,
  }));

  return (
    <div className="space-y-6">
      <div className="glass-card flex flex-col justify-between gap-4 p-6 md:flex-row md:items-end">
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-white">AI Skill Gap Analyzer</h1>
          <p className="mt-1 text-sm text-slate-400">
            Compare your verified assessment &amp; profile skills against target role benchmarks.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            aria-label="Target career role"
            className="input-field w-64"
            value={selectedCareerId}
            onChange={(e) => setSelectedCareerId(e.target.value)}
          >
            {careers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <button onClick={handleAnalyze} disabled={analyzing} className="btn-primary">
            {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Target className="h-4 w-4" />}
            {analyzing ? "Analyzing..." : "Analyze Skill Gap"}
          </button>
        </div>
      </div>

      {report ? (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="glass-card p-5">
              <p className="text-xs font-semibold uppercase text-slate-400">Overall Skill Score</p>
              <p className="mt-2 text-3xl font-extrabold text-blue-400">{report.overall_skill_score}%</p>
            </div>
            <div className="glass-card p-5">
              <p className="text-xs font-semibold uppercase text-slate-400">Overall Skill Gap</p>
              <p className="mt-2 text-3xl font-extrabold text-amber-400">{report.overall_gap_percentage}%</p>
            </div>
            <div className="glass-card p-5">
              <p className="text-xs font-semibold uppercase text-slate-400">Role Readiness</p>
              <p className="mt-2 text-3xl font-extrabold text-emerald-400">{report.readiness_percentage}%</p>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="glass-card p-5">
              <h2 className="mb-3 text-base font-semibold text-white">
                Skill Benchmark Comparison ({report.career_title})
              </h2>
              <SkillRadarChart data={radarData} />
            </div>

            <div className="glass-card p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-base font-semibold text-white">
                  <Sparkles className="h-4 w-4 text-purple-400" />
                  Gemini RAG Explanation
                </h2>
                <StatusBadge status={report.ai_status} />
              </div>

              {report.ai_status === "GENERATED" && report.ai_explanation ? (
                <div className="space-y-3 text-sm text-slate-200">
                  <p>{report.ai_explanation.executive_summary}</p>
                  <div>
                    <p className="text-xs font-semibold uppercase text-indigo-300">Priority Focus Areas</p>
                    <ul className="mt-1 list-disc pl-5 text-xs text-slate-300">
                      {(report.ai_explanation.priority_focus_areas || []).map((f) => (
                        <li key={f}>{f}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="text-xs font-semibold uppercase text-indigo-300">Actionable Recommendations</p>
                    <ul className="mt-1 list-disc pl-5 text-xs text-slate-300">
                      {(report.ai_explanation.actionable_recommendations || []).map((r) => (
                        <li key={r}>{r}</li>
                      ))}
                    </ul>
                  </div>
                  <p className="rounded-xl bg-navy-900/90 p-3 text-xs text-slate-300">
                    <strong>Study Strategy:</strong> {report.ai_explanation.study_strategy}
                  </p>
                </div>
              ) : (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs leading-relaxed text-amber-200">
                  <strong>Gemini AI Explanation Status: {report.ai_status}</strong>
                  <p className="mt-1">
                    {report.ai_status === "NOT_CONFIGURED"
                      ? "GEMINI_API_KEY is not configured in the backend .env file. Numerical skill gaps above are 100% computed from your verified backend records."
                      : report.ai_explanation?.error || "Click 'Analyze Skill Gap' to generate an AI explanation."}
                  </p>
                </div>
              )}

              {report.rag_sources?.length > 0 && (
                <div className="border-t border-slate-800 pt-3">
                  <p className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-slate-400">
                    <BookOpen className="h-3.5 w-3.5" /> Retrieved Knowledge Sources
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {report.rag_sources.map((s, i) => (
                      <span key={i} className="rounded-lg bg-navy-900 px-2.5 py-1 text-[11px] text-slate-300">
                        {s.title}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Skill Breakdown Table */}
          <div className="glass-card overflow-hidden">
            <div className="border-b border-slate-800 px-6 py-4">
              <h2 className="text-base font-semibold text-white">Detailed Skill Breakdown</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-navy-900/80 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-6 py-3">Skill</th>
                    <th className="px-6 py-3">Current</th>
                    <th className="px-6 py-3">Required</th>
                    <th className="px-6 py-3">Gap</th>
                    <th className="px-6 py-3">Status</th>
                    <th className="px-6 py-3">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {report.comparisons.map((row) => (
                    <tr key={row.skill} className="hover:bg-navy-900/40">
                      <td className="px-6 py-3.5 font-medium text-white">{row.skill}</td>
                      <td className="px-6 py-3.5 text-blue-300">{row.current_level}%</td>
                      <td className="px-6 py-3.5 text-slate-300">{row.required_level}%</td>
                      <td className="px-6 py-3.5 font-semibold text-amber-300">
                        {row.gap > 0 ? `-${row.gap}%` : "Met"}
                      </td>
                      <td className="px-6 py-3.5">
                        <StatusBadge status={row.status} />
                      </td>
                      <td className="px-6 py-3.5 text-xs text-slate-400">{row.source}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        <div className="glass-card p-10 text-center text-slate-400">
          Select a target career above and click <strong>Analyze Skill Gap</strong> to generate your report.
        </div>
      )}
    </div>
  );
}
