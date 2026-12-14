import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Map, Target, Briefcase, GraduationCap } from "lucide-react";
import { careerAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function CareerDetailsPage() {
  const { id } = useParams();
  const toast = useToast();
  const navigate = useNavigate();
  const [career, setCareer] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    careerAPI
      .getById(id)
      .then(({ data }) => setCareer(data))
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [id, toast]);

  if (loading) return <LoadingSpinner label="Loading career blueprint..." />;
  if (!career) return <div className="glass-card p-8 text-center text-slate-300">Career not found.</div>;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link to="/careers" className="btn-secondary">
        <ArrowLeft className="h-4 w-4" /> Back to Career Matches
      </Link>

      <div className="glass-card p-6 sm:p-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
          <div>
            <h1 className="text-2xl font-bold text-white sm:text-3xl">{career.title}</h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-300">{career.description}</p>
            {career.salary_range && (
              <p className="mt-2 text-xs font-semibold text-emerald-400">
                Typical Compensation: {career.salary_range}
              </p>
            )}
          </div>
          <div className="flex shrink-0 flex-col gap-2">
            <button onClick={() => navigate("/skill-gap")} className="btn-secondary">
              <Target className="h-4 w-4" /> Analyze Gap
            </button>
            <button onClick={() => navigate("/roadmap")} className="btn-primary">
              <Map className="h-4 w-4" /> Build Roadmap
            </button>
          </div>
        </div>

        <div className="mt-8 grid gap-6 md:grid-cols-2">
          <div>
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-indigo-300">
              Required Skill Benchmarks
            </h2>
            <div className="space-y-2.5">
              {Object.entries(career.required_skills || {}).map(([skill, val]) => (
                <div key={skill}>
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="font-medium text-white">{skill}</span>
                    <span className="text-blue-300">{val}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-navy-900">
                    <div
                      className="h-2 rounded-full bg-gradient-to-r from-blue-500 to-purple-500"
                      style={{ width: `${val}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-5">
            <div>
              <h2 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-indigo-300">
                <GraduationCap className="h-4 w-4" /> Recommended Courses
              </h2>
              <ul className="space-y-1.5 text-sm text-slate-300">
                {(career.recommended_courses || []).map((c) => (
                  <li key={c} className="rounded-lg bg-navy-900/70 px-3 py-2">
                    {c}
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h2 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-indigo-300">
                <Briefcase className="h-4 w-4" /> Career Opportunities
              </h2>
              <div className="flex flex-wrap gap-2">
                {(career.career_opportunities || []).map((op) => (
                  <span key={op} className="rounded-full border border-slate-700 bg-navy-900 px-3 py-1 text-xs text-slate-200">
                    {op}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
