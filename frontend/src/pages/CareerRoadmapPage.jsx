import React, { useEffect, useState } from "react";
import { Map, CheckCircle2, Circle, Clock, Loader2, Sparkles } from "lucide-react";
import { careerAPI, extractErrorMessage, roadmapAPI } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";

export default function CareerRoadmapPage() {
  const toast = useToast();
  const [careers, setCareers] = useState([]);
  const [careerId, setCareerId] = useState("");
  const [weeklyHours, setWeeklyHours] = useState(12);
  const [targetWeeks, setTargetWeeks] = useState(12);
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    Promise.all([careerAPI.list(), roadmapAPI.list()])
      .then(([cRes, rRes]) => {
        const list = cRes.data.careers || [];
        setCareers(list);
        if (rRes.data.active_roadmap) {
          setRoadmap(rRes.data.active_roadmap);
          setCareerId(rRes.data.active_roadmap.career_id);
        } else if (list.length) {
          setCareerId(list[0].id);
        }
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [toast]);

  const handleGenerate = async (confirmOverwrite = false) => {
    setGenerating(true);
    try {
      const { data } = await roadmapAPI.generate({
        career_id: careerId,
        weekly_hours: Number(weeklyHours),
        target_weeks: Number(targetWeeks),
        confirm_overwrite: confirmOverwrite,
      });
      setRoadmap(data);
      toast.success(`Roadmap generated for ${data.career_title}!`);
    } catch (err) {
      if (err?.response?.status === 409) {
        const confirmed = window.confirm(
          "You already have saved task progress on this career roadmap. Regenerating will create a new roadmap. Continue?"
        );
        if (confirmed) {
          await handleGenerate(true);
          return;
        }
      } else {
        toast.error(extractErrorMessage(err));
      }
    } finally {
      setGenerating(false);
    }
  };

  const toggleTaskStatus = async (task) => {
    const nextStatus =
      task.status === "completed" ? "pending" : task.status === "in_progress" ? "completed" : "in_progress";
    try {
      const { data } = await roadmapAPI.updateProgress({
        roadmap_id: roadmap.id,
        task_id: task.task_id,
        status: nextStatus,
      });
      setRoadmap(data);
      toast.success(`Task marked ${nextStatus.replace("_", " ")}.`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner label="Loading your learning roadmap..." />;

  return (
    <div className="space-y-6">
      {/* Generator Controls */}
      <div className="glass-card p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
          <div>
            <h1 className="text-2xl font-bold text-white">AI Career Learning Roadmap</h1>
            <p className="mt-1 text-sm text-slate-400">
              Beginner, Intermediate &amp; Advanced milestones personalized to your verified skill gaps.
            </p>
          </div>

          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label className="mb-1 block text-xs text-slate-400">Target Career</label>
              <select className="input-field w-52" value={careerId} onChange={(e) => setCareerId(e.target.value)}>
                {careers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Hours/Week</label>
              <input
                type="number"
                min={2}
                max={60}
                className="input-field w-24"
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Weeks</label>
              <input
                type="number"
                min={4}
                max={52}
                className="input-field w-24"
                value={targetWeeks}
                onChange={(e) => setTargetWeeks(e.target.value)}
              />
            </div>
            <button onClick={() => handleGenerate(false)} disabled={generating} className="btn-primary">
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {generating ? "Generating..." : "Generate Roadmap"}
            </button>
          </div>
        </div>
      </div>

      {roadmap ? (
        <>
          {/* Progress Summary */}
          <div className="glass-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2.5">
                  <h2 className="text-xl font-bold text-white">{roadmap.career_title} Roadmap</h2>
                  <StatusBadge status={roadmap.ai_status} />
                </div>
                <p className="mt-1 text-sm text-slate-300">{roadmap.overview}</p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-extrabold text-emerald-400">{roadmap.progress_percentage}%</p>
                <p className="text-xs text-slate-400">
                  {roadmap.completed_tasks} of {roadmap.total_tasks} tasks completed
                </p>
              </div>
            </div>
            <div className="mt-4 h-3 w-full overflow-hidden rounded-full bg-navy-900">
              <div
                className="h-full rounded-full bg-gradient-to-r from-blue-500 via-indigo-500 to-emerald-500 transition-all"
                style={{ width: `${roadmap.progress_percentage}%` }}
              />
            </div>
          </div>

          {/* 3 Levels: Beginner, Intermediate, Advanced */}
          <div className="grid gap-5 lg:grid-cols-3">
            {(roadmap.levels || []).map((lvl) => (
              <div key={lvl.level} className="glass-card p-5 space-y-3">
                <span className="inline-block rounded-full bg-indigo-500/20 px-3 py-1 text-xs font-bold uppercase text-indigo-300">
                  {lvl.level} Level
                </span>
                <p className="text-sm text-slate-200">{lvl.summary}</p>
                <div>
                  <p className="text-xs font-semibold text-slate-400">Focus Topics</p>
                  <ul className="mt-1 list-disc pl-4 text-xs text-slate-300 space-y-1">
                    {(lvl.focus_topics || []).map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-semibold text-slate-400">Tools &amp; Mini-Projects</p>
                  <p className="mt-1 text-xs text-blue-300">{(lvl.tools || []).join(", ")}</p>
                  <p className="mt-1 text-xs text-emerald-300">{(lvl.mini_projects || []).join(" | ")}</p>
                </div>
              </div>
            ))}
          </div>

          {/* Interactive Task Checklist */}
          <div className="glass-card p-6">
            <h2 className="mb-4 text-lg font-semibold text-white">Interactive Learning Tasks</h2>
            <div className="space-y-3">
              {(roadmap.tasks || []).map((task) => (
                <div
                  key={task.task_id}
                  className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800 bg-navy-900/80 p-4 sm:flex-row sm:items-center"
                >
                  <div className="flex items-start gap-3">
                    <button
                      type="button"
                      onClick={() => toggleTaskStatus(task)}
                      className="mt-0.5 text-blue-400 hover:text-emerald-400"
                      aria-label={`Toggle status for ${task.title}`}
                    >
                      {task.status === "completed" ? (
                        <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                      ) : task.status === "in_progress" ? (
                        <Clock className="h-5 w-5 text-blue-400" />
                      ) : (
                        <Circle className="h-5 w-5 text-slate-500" />
                      )}
                    </button>
                    <div>
                      <p
                        className={`text-sm font-semibold ${
                          task.status === "completed" ? "line-through text-slate-400" : "text-white"
                        }`}
                      >
                        {task.title}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-400">{task.description}</p>
                      <p className="mt-1 text-[11px] text-indigo-300">
                        Week {task.week_number} &bull; {task.estimated_hours} hrs &bull; {task.level}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={task.status} />
                </div>
              ))}
            </div>
          </div>
        </>
      ) : (
        <div className="glass-card p-10 text-center text-slate-400">
          <Map className="mx-auto mb-3 h-8 w-8 text-indigo-400" />
          Choose your target career above and click <strong>Generate Roadmap</strong> to start tracking your plan.
        </div>
      )}
    </div>
  );
}
