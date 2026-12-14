import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Compass, CheckCircle2, ArrowRight, RefreshCw, Loader2 } from "lucide-react";
import { careerAPI, extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";

export default function CareerRecommendationsPage() {
  const { user, refreshUser } = useAuth();
  const toast = useToast();
  const [recs, setRecs] = useState([]);
  const [aiStatus, setAiStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadRecommendations = async (includeAI = false) => {
    try {
      const { data } = await careerAPI.recommend({ include_ai_explanation: includeAI });
      setRecs(data.recommendations || []);
      setAiStatus(data.ai_status || "NOT_REQUESTED");
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadRecommendations(false);
  }, []);

  const handleSelectGoal = async (careerId, title) => {
    try {
      await careerAPI.selectGoal(careerId);
      await refreshUser();
      toast.success(`Career goal saved: ${title}`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner label="Computing career compatibility across 7 roles..." />;

  return (
    <div className="space-y-6">
      <div className="glass-card flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">AI Career Recommendations</h1>
          <p className="mt-1 text-sm text-slate-400">
            Transparent compatibility scoring combining verified skills (65%), interests (20%), and education (15%).
          </p>
        </div>
        <div className="flex items-center gap-3">
          {aiStatus && <StatusBadge status={aiStatus} label={`AI: ${aiStatus}`} />}
          <button
            onClick={() => {
              setRefreshing(true);
              loadRecommendations(true);
            }}
            disabled={refreshing}
            className="btn-primary"
          >
            {refreshing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Recompute with AI
          </button>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {recs.map((career) => {
          const isGoal = user?.target_career_id === career.career_id;
          return (
            <div key={career.career_id} className="glass-card flex flex-col justify-between p-6">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-white">{career.title}</h2>
                    <p className="mt-1 text-xs text-slate-400">{career.description}</p>
                  </div>
                  <div className="shrink-0 rounded-xl bg-gradient-to-br from-blue-600/25 to-purple-600/25 px-3 py-2 text-center ring-1 ring-indigo-500/40">
                    <span className="text-lg font-extrabold text-white">{career.compatibility_percentage}%</span>
                    <span className="block text-[10px] text-indigo-300">Match</span>
                  </div>
                </div>

                {career.ai_explanation && (
                  <p className="mt-3 rounded-xl border border-indigo-500/30 bg-indigo-500/10 p-3 text-xs text-indigo-100">
                    {career.ai_explanation}
                  </p>
                )}

                <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
                  <div className="rounded-lg bg-navy-900 p-2">
                    <p className="text-slate-400">Skills</p>
                    <p className="font-bold text-blue-300">{career.skill_match_score}%</p>
                  </div>
                  <div className="rounded-lg bg-navy-900 p-2">
                    <p className="text-slate-400">Interests</p>
                    <p className="font-bold text-purple-300">{career.interest_match_score}%</p>
                  </div>
                  <div className="rounded-lg bg-navy-900 p-2">
                    <p className="text-slate-400">Education</p>
                    <p className="font-bold text-emerald-300">{career.education_match_score}%</p>
                  </div>
                </div>

                <div className="mt-4 space-y-2 text-xs">
                  <p className="text-slate-300">
                    <strong className="text-emerald-400">Strong Matches:</strong>{" "}
                    {career.strong_matching_skills?.length ? career.strong_matching_skills.join(", ") : "Build core skills first"}
                  </p>
                  <p className="text-slate-300">
                    <strong className="text-amber-400">Missing Skills:</strong>{" "}
                    {career.missing_skills?.length ? career.missing_skills.join(", ") : "None!"}
                  </p>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-4">
                <button
                  type="button"
                  onClick={() => handleSelectGoal(career.career_id, career.title)}
                  className={isGoal ? "btn-secondary border-emerald-500/50 text-emerald-300" : "btn-secondary"}
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {isGoal ? "Selected Goal" : "Set Career Goal"}
                </button>
                <Link to={`/careers/${career.career_id}`} className="btn-primary">
                  <Compass className="h-4 w-4" /> View Details <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
