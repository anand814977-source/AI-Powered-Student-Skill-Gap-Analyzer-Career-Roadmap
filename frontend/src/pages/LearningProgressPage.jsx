import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Clock, Circle, Map } from "lucide-react";
import { extractErrorMessage, roadmapAPI } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";
import { LearningProgressChart } from "../charts/DashboardCharts";

export default function LearningProgressPage() {
  const toast = useToast();
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    roadmapAPI
      .list()
      .then(({ data }) => setRoadmap(data.active_roadmap))
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [toast]);

  const setTaskStatus = async (taskId, status) => {
    try {
      const { data } = await roadmapAPI.updateProgress({
        roadmap_id: roadmap.id,
        task_id: taskId,
        status,
      });
      setRoadmap(data);
      toast.success("Progress saved.");
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner label="Loading progress tracker..." />;

  if (!roadmap) {
    return (
      <div className="glass-card p-10 text-center">
        <h1 className="text-xl font-bold text-white">No Active Roadmap Yet</h1>
        <p className="mt-2 text-sm text-slate-400">Generate a career roadmap first to track weekly task progress.</p>
        <Link to="/roadmap" className="btn-primary mt-5 inline-flex">
          <Map className="h-4 w-4" /> Go to Roadmap Generator
        </Link>
      </div>
    );
  }

  const chartData = ["beginner", "intermediate", "advanced"].map((lvl) => {
    const group = (roadmap.tasks || []).filter((t) => t.level === lvl);
    const completed = group.filter((t) => t.status === "completed").length;
    return { level: lvl.toUpperCase(), completed, remaining: group.length - completed };
  });

  return (
    <div className="space-y-6">
      <div className="glass-card p-6">
        <h1 className="text-2xl font-bold text-white">Learning Progress Tracker</h1>
        <p className="mt-1 text-sm text-slate-400">
          Active Career Goal: <strong className="text-white">{roadmap.career_title}</strong> &bull;{" "}
          {roadmap.progress_percentage}% overall completion
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-5">
          <h2 className="mb-3 text-base font-semibold text-white">Completion by Difficulty Tier</h2>
          <LearningProgressChart data={chartData} />
        </div>

        <div className="glass-card p-5 space-y-3">
          <h2 className="text-base font-semibold text-white">Monthly Milestones</h2>
          {(roadmap.monthly_milestones || []).map((m) => (
            <div key={m.month} className="rounded-xl border border-slate-800 bg-navy-900/80 p-3.5">
              <p className="text-xs font-bold uppercase text-indigo-400">Month {m.month}: {m.title}</p>
              <p className="mt-1 text-sm text-slate-300">{m.deliverable}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="glass-card p-6">
        <h2 className="mb-4 text-base font-semibold text-white">Update Task Status</h2>
        <div className="space-y-3">
          {(roadmap.tasks || []).map((task) => (
            <div
              key={task.task_id}
              className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800 bg-navy-900/70 p-4 sm:flex-row sm:items-center"
            >
              <div>
                <p className="text-sm font-semibold text-white">{task.title}</p>
                <p className="text-xs text-slate-400">
                  Week {task.week_number} &bull; {task.level}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={task.status} />
                <button
                  type="button"
                  onClick={() => setTaskStatus(task.task_id, "pending")}
                  className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-navy-800"
                >
                  <Circle className="mr-1 inline h-3 w-3" /> Pending
                </button>
                <button
                  type="button"
                  onClick={() => setTaskStatus(task.task_id, "in_progress")}
                  className="rounded-lg border border-blue-500/40 px-2.5 py-1 text-xs text-blue-300 hover:bg-blue-950/50"
                >
                  <Clock className="mr-1 inline h-3 w-3" /> In Progress
                </button>
                <button
                  type="button"
                  onClick={() => setTaskStatus(task.task_id, "completed")}
                  className="rounded-lg border border-emerald-500/40 px-2.5 py-1 text-xs text-emerald-300 hover:bg-emerald-950/50"
                >
                  <CheckCircle2 className="mr-1 inline h-3 w-3" /> Done
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
