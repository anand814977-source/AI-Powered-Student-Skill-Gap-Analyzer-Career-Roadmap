import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, XCircle, ArrowLeft, Target } from "lucide-react";
import { assessmentAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function AssessmentResultPage() {
  const { id } = useParams();
  const toast = useToast();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    assessmentAPI
      .getById(id)
      .then(({ data }) => setResult(data))
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [id, toast]);

  if (loading) return <LoadingSpinner label="Loading assessment breakdown..." />;
  if (!result) return <div className="glass-card p-8 text-center text-slate-300">Assessment result not found.</div>;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/assessments" className="btn-secondary">
          <ArrowLeft className="h-4 w-4" /> Back to Assessments
        </Link>
        <Link to="/skill-gap" className="btn-primary">
          <Target className="h-4 w-4" /> Run AI Skill Gap Analysis
        </Link>
      </div>

      <div className="glass-card p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-indigo-400">Verified Assessment Result</p>
            <h1 className="mt-1 text-2xl font-bold text-white">{result.category}</h1>
            <p className="mt-1 text-sm text-slate-400">
              Completed on {result.created_at.slice(0, 10)} &bull; Time taken: {result.time_taken_seconds}s
            </p>
          </div>
          <div className="rounded-2xl border border-indigo-500/40 bg-indigo-500/15 px-6 py-4 text-center">
            <p className="text-3xl font-extrabold text-white">{result.score_percentage}%</p>
            <p className="text-xs text-indigo-200">
              {result.correct_answers} / {result.total_questions} Correct
            </p>
          </div>
        </div>

        {/* Difficulty breakdown */}
        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          {Object.entries(result.difficulty_breakdown || {}).map(([lvl, stats]) => (
            <div key={lvl} className="rounded-xl border border-slate-800 bg-navy-900/80 p-3.5">
              <p className="text-xs font-semibold uppercase text-slate-400">{lvl}</p>
              <p className="mt-1 text-lg font-bold text-white">{stats.percentage}%</p>
              <p className="text-xs text-slate-400">
                {stats.correct}/{stats.total} correct
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Question Review */}
      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-white">Question-by-Question Review</h2>
        {(result.question_reviews || []).map((q, idx) => (
          <div key={q.question_id} className="glass-card p-5">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-medium text-white">
                {idx + 1}. {q.prompt}
              </p>
              {q.is_correct ? (
                <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-400" />
              ) : (
                <XCircle className="h-5 w-5 shrink-0 text-rose-400" />
              )}
            </div>
            <p className="mt-2 text-xs text-slate-400">
              Your answer: Option {q.selected_option !== null && q.selected_option !== undefined ? String.fromCharCode(65 + q.selected_option) : "Skipped"} &bull;{" "}
              Correct answer: Option {String.fromCharCode(65 + q.correct_option)}
            </p>
            {q.explanation && (
              <p className="mt-2 rounded-lg bg-navy-900/80 px-3 py-2 text-xs text-slate-300">
                {q.explanation}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
