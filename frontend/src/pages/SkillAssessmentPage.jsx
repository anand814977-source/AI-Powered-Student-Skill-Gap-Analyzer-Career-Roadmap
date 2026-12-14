import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Play, Clock, CheckCircle2, History, Loader2 } from "lucide-react";
import { assessmentAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

const CATEGORIES = [
  "Python",
  "Java",
  "C++",
  "JavaScript",
  "HTML/CSS",
  "Database Management",
  "SQL",
  "Web Development",
  "Artificial Intelligence",
  "Machine Learning",
  "Data Structures",
  "Problem Solving",
  "Communication Skills",
];

export default function SkillAssessmentPage() {
  const toast = useToast();
  const navigate = useNavigate();

  const [selectedCategory, setSelectedCategory] = useState("Python");
  const [difficulty, setDifficulty] = useState("mixed");
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [history, setHistory] = useState([]);
  const [loadingQuestions, setLoadingQuestions] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [quizStarted, setQuizStarted] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  useEffect(() => {
    assessmentAPI
      .history()
      .then(({ data }) => setHistory(data.assessments || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!quizStarted) return undefined;
    const timer = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [quizStarted]);

  const startAssessment = async () => {
    setLoadingQuestions(true);
    try {
      const { data } = await assessmentAPI.listQuestions({
        category: selectedCategory,
        difficulty,
        limit: 20,
      });
      if (!data.questions?.length) {
        toast.info(`No questions found for ${selectedCategory} (${difficulty}). Try 'mixed'.`);
        return;
      }
      setQuestions(data.questions);
      setAnswers({});
      setElapsedSeconds(0);
      setQuizStarted(true);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoadingQuestions(false);
    }
  };

  const handleSubmit = async () => {
    if (Object.keys(answers).length === 0) {
      toast.error("Please answer at least one question before submitting.");
      return;
    }
    setSubmitting(true);
    try {
      const { data } = await assessmentAPI.submit({
        category: selectedCategory,
        difficulty,
        answers,
        time_taken_seconds: elapsedSeconds,
      });
      toast.success(`Assessment graded: ${data.score_percentage}% (${data.correct_answers}/${data.total_questions})`);
      navigate(`/assessments/results/${data.id}`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const formatTime = (sec) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">Skill Assessment Center</h1>
          <p className="text-sm text-slate-400">
            Select any of the 13 technical &amp; professional domains to verify your actual proficiency.
          </p>
        </div>
        {quizStarted && (
          <div className="inline-flex items-center gap-2 rounded-xl border border-blue-500/40 bg-blue-500/15 px-4 py-2 text-sm font-semibold text-blue-300">
            <Clock className="h-4 w-4" />
            Elapsed: {formatTime(elapsedSeconds)}
          </div>
        )}
      </div>

      {!quizStarted ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="glass-card space-y-5 p-6 lg:col-span-2">
            <div>
              <h2 className="mb-3 text-base font-semibold text-white">1. Choose Skill Domain</h2>
              <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-3">
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => setSelectedCategory(cat)}
                    className={`rounded-xl border px-3.5 py-2.5 text-left text-xs font-semibold transition ${
                      selectedCategory === cat
                        ? "border-blue-500 bg-blue-600/20 text-white ring-1 ring-blue-500/40"
                        : "border-slate-800 bg-navy-900/70 text-slate-300 hover:border-slate-600"
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <h2 className="mb-3 text-base font-semibold text-white">2. Select Difficulty</h2>
              <div className="flex flex-wrap gap-2.5">
                {["mixed", "beginner", "intermediate", "advanced"].map((lvl) => (
                  <button
                    key={lvl}
                    type="button"
                    onClick={() => setDifficulty(lvl)}
                    className={`rounded-xl border px-4 py-2 text-xs font-semibold capitalize transition ${
                      difficulty === lvl
                        ? "border-purple-500 bg-purple-600/20 text-purple-200"
                        : "border-slate-800 bg-navy-900 text-slate-400 hover:border-slate-600"
                    }`}
                  >
                    {lvl}
                  </button>
                ))}
              </div>
            </div>

            <button onClick={startAssessment} disabled={loadingQuestions} className="btn-primary">
              {loadingQuestions ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              {loadingQuestions ? "Loading Questions..." : `Start ${selectedCategory} Assessment`}
            </button>
          </div>

          <div className="glass-card p-6">
            <div className="mb-4 flex items-center gap-2">
              <History className="h-4 w-4 text-indigo-400" />
              <h2 className="text-base font-semibold text-white">Past Assessments</h2>
            </div>
            {!history.length ? (
              <p className="text-sm text-slate-400">No assessment history recorded yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
                {history.map((item) => (
                  <Link
                    key={item.id}
                    to={`/assessments/results/${item.id}`}
                    className="block rounded-xl border border-slate-800 bg-navy-900/80 p-3 transition hover:border-indigo-500/40"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold text-white">{item.category}</span>
                      <span className="text-xs font-bold text-blue-400">{item.score_percentage}%</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      {item.correct_answers}/{item.total_questions} correct &bull; {item.created_at.slice(0, 10)}
                    </p>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          {questions.map((q, idx) => (
            <div key={q.id} className="glass-card p-6">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                  Question {idx + 1} of {questions.length}
                </span>
                <span className="rounded-full border border-slate-700 bg-navy-900 px-2.5 py-0.5 text-xs capitalize text-slate-300">
                  {q.difficulty}
                </span>
              </div>
              <p className="mb-4 text-base font-medium text-white">{q.prompt}</p>
              <div className="grid gap-2.5">
                {q.options.map((opt, optIdx) => {
                  const chosen = answers[q.id] === optIdx;
                  return (
                    <button
                      key={optIdx}
                      type="button"
                      onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                      className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition ${
                        chosen
                          ? "border-blue-500 bg-blue-600/20 text-white"
                          : "border-slate-800 bg-navy-900/80 text-slate-300 hover:border-slate-600"
                      }`}
                    >
                      <span
                        className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-bold ${
                          chosen ? "border-blue-400 bg-blue-500 text-white" : "border-slate-600 text-slate-400"
                        }`}
                      >
                        {String.fromCharCode(65 + optIdx)}
                      </span>
                      <span>{opt}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          <div className="flex flex-wrap items-center justify-between gap-4">
            <button type="button" onClick={() => setQuizStarted(false)} className="btn-secondary">
              Cancel Assessment
            </button>
            <button type="button" onClick={handleSubmit} disabled={submitting} className="btn-primary px-6 py-3">
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
              {submitting ? "Grading..." : `Submit Assessment (${Object.keys(answers).length}/${questions.length} answered)`}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
