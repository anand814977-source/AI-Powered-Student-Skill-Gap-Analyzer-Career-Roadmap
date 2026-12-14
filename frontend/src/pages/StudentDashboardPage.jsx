import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Award,
  Target,
  Compass,
  CheckSquare,
  Clock,
  ClipboardCheck,
  ArrowRight,
  Sparkles,
} from "lucide-react";
import { aiAPI, extractErrorMessage, studentAPI } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import {
  AssessmentPerformanceChart,
  CareerCompatibilityChart,
  LearningProgressChart,
  SkillRadarChart,
} from "../charts/DashboardCharts";

export default function StudentDashboardPage() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [sysStatus, setSysStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [dashRes, statusRes] = await Promise.all([
          studentAPI.getDashboard(),
          aiAPI.status().catch(() => ({ data: null })),
        ]);
        if (active) {
          setData(dashRes.data);
          setSysStatus(statusRes.data);
        }
      } catch (err) {
        if (active) toast.error(extractErrorMessage(err, "Failed to load dashboard."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [toast]);

  if (loading) return <LoadingSpinner label="Loading your live career telemetry..." />;
  if (!data) return <div className="glass-card p-8 text-center text-slate-300">Unable to load dashboard data.</div>;

  const { student, stats, recommended_careers, assessment_history, charts, active_roadmap_summary } = data;

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="glass-card relative overflow-hidden p-6">
        <div className="pointer-events-none absolute right-0 top-0 h-44 w-72 rounded-full bg-gradient-to-bl from-indigo-600/20 to-purple-600/10 blur-2xl" />
        <div className="relative flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-bold text-white">Welcome back, {student.full_name}</h1>
              {sysStatus?.gemini && (
                <StatusBadge
                  status={sysStatus.gemini.status}
                  label={`Gemini AI: ${sysStatus.gemini.status}`}
                />
              )}
            </div>
            <p className="mt-1 text-sm text-slate-400">
              {student.college_name || "Engineering Student"} &bull; {student.branch || "General"} &bull;{" "}
              {student.academic_year || "Student"}
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link to="/assessments" className="btn-secondary">
              <ClipboardCheck className="h-4 w-4" /> Take Assessment
            </Link>
            <Link to="/skill-gap" className="btn-primary">
              <Sparkles className="h-4 w-4" /> Analyze Skill Gap
            </Link>
          </div>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard
          title="Skills Assessed"
          value={stats.total_skills_assessed}
          subtitle={`${stats.total_assessments_taken} total attempts`}
          icon={ClipboardCheck}
          accent="blue"
        />
        <StatCard
          title="Overall Skill Score"
          value={`${stats.overall_skill_score}%`}
          subtitle="Verified + profile average"
          icon={Award}
          accent="emerald"
        />
        <StatCard
          title="Skill Gap"
          value={`${stats.skill_gap_percentage}%`}
          subtitle="Avg normalized gap"
          icon={Target}
          accent="amber"
        />
        <StatCard
          title="Top Career Fit"
          value={`${stats.top_career_compatibility}%`}
          subtitle={recommended_careers?.[0]?.title || "Run recommendation"}
          icon={Compass}
          accent="purple"
        />
        <StatCard
          title="Learning Progress"
          value={`${stats.learning_progress}%`}
          subtitle={`${stats.completed_tasks} done / ${stats.pending_tasks} pending`}
          icon={CheckSquare}
          accent="blue"
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Skill Radar (Current vs Required)</h2>
            <Link to="/skill-gap" className="text-xs font-medium text-blue-400 hover:text-blue-300">
              Deep Dive &rarr;
            </Link>
          </div>
          <SkillRadarChart data={charts?.skill_radar} />
        </div>

        <div className="glass-card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Career Compatibility Ranking</h2>
            <Link to="/careers" className="text-xs font-medium text-blue-400 hover:text-blue-300">
              View All 7 Careers &rarr;
            </Link>
          </div>
          <CareerCompatibilityChart data={charts?.career_compatibility} />
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <h2 className="mb-3 text-base font-semibold text-white">Assessment Performance History</h2>
          <AssessmentPerformanceChart data={charts?.assessment_performance} />
        </div>

        <div className="glass-card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Roadmap Task Progress by Tier</h2>
            <Link to="/roadmap" className="text-xs font-medium text-blue-400 hover:text-blue-300">
              {active_roadmap_summary ? "Resume Roadmap" : "Create Roadmap"} &rarr;
            </Link>
          </div>
          <LearningProgressChart data={charts?.learning_progress} />
        </div>
      </div>

      {/* Recommended Careers + Recent Assessments */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <h2 className="mb-4 text-base font-semibold text-white">Top Recommended Careers</h2>
          <div className="space-y-3">
            {(recommended_careers || []).map((c) => (
              <Link
                key={c.career_id}
                to={`/careers/${c.career_id}`}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-navy-900/70 p-3.5 transition hover:border-indigo-500/40"
              >
                <div>
                  <p className="font-semibold text-white">{c.title}</p>
                  <p className="text-xs text-slate-400">
                    Missing: {c.missing_skills?.length ? c.missing_skills.slice(0, 3).join(", ") : "None"}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-indigo-500/20 px-2.5 py-1 text-xs font-bold text-indigo-300">
                    {c.compatibility_percentage}%
                  </span>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                </div>
              </Link>
            ))}
          </div>
        </div>

        <div className="glass-card p-5">
          <h2 className="mb-4 text-base font-semibold text-white">Recent Assessments</h2>
          {!assessment_history?.length ? (
            <div className="py-10 text-center text-sm text-slate-400">
              No assessments completed yet.{" "}
              <Link to="/assessments" className="font-semibold text-blue-400 underline">
                Start your first quiz
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {assessment_history.slice(0, 5).map((a) => (
                <Link
                  key={a.id}
                  to={`/assessments/results/${a.id}`}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-navy-900/70 p-3.5 transition hover:border-blue-500/40"
                >
                  <div>
                    <p className="font-semibold text-white">{a.category}</p>
                    <p className="flex items-center gap-1.5 text-xs text-slate-400">
                      <Clock className="h-3 w-3" /> {a.created_at.slice(0, 10)} &bull; {a.correct_answers}/
                      {a.total_questions} correct
                    </p>
                  </div>
                  <span className="rounded-lg bg-blue-500/20 px-2.5 py-1 text-xs font-bold text-blue-300">
                    {a.score_percentage}%
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
