import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { Sparkles, UserPlus, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { extractErrorMessage } from "../services/api";

const POPULAR_INTERESTS = [
  "Python Development",
  "Full Stack Web",
  "Data Science",
  "Data Analytics",
  "Artificial Intelligence",
  "Cloud & DevOps",
  "Cybersecurity",
];

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [selectedInterests, setSelectedInterests] = useState(["Full Stack Web", "Artificial Intelligence"]);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      college_name: "",
      branch: "Computer Science",
      academic_year: "3rd Year",
      skills_text: "Python: 60, SQL: 45, JavaScript: 50",
    },
  });

  const toggleInterest = (interest) => {
    setSelectedInterests((prev) =>
      prev.includes(interest) ? prev.filter((item) => item !== interest) : [...prev, interest]
    );
  };

  const parseSkillsText = (text) => {
    const out = {};
    if (!text) return out;
    text.split(",").forEach((entry) => {
      const [name, rawVal] = entry.split(":");
      if (name && name.trim()) {
        const num = Number(rawVal?.trim() ?? 50);
        out[name.trim()] = Number.isFinite(num) ? Math.max(0, Math.min(100, Math.round(num))) : 50;
      }
    });
    return out;
  };

  const onSubmit = async (formValues) => {
    setSubmitting(true);
    try {
      const payload = {
        full_name: formValues.full_name,
        email: formValues.email,
        password: formValues.password,
        college_name: formValues.college_name,
        branch: formValues.branch,
        academic_year: formValues.academic_year,
        technical_skills: parseSkillsText(formValues.skills_text),
        career_interests: selectedInterests,
      };
      await registerUser(payload);
      toast.success("Account created! Welcome to SkillGap AI.");
      navigate("/dashboard");
    } catch (err) {
      toast.error(extractErrorMessage(err, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-navy-950 px-4 py-12">
      <div className="w-full max-w-2xl">
        <div className="mb-8 text-center">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl gradient-primary shadow-glow">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <span className="text-xl font-bold text-white">SkillGap AI</span>
          </Link>
          <h1 className="mt-4 text-2xl font-bold text-white sm:text-3xl">Create Student Account</h1>
          <p className="mt-1 text-sm text-slate-400">
            Set up your academic profile and start analyzing your career readiness.
          </p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="glass-card space-y-5 p-6 sm:p-8" noValidate>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="full_name" className="mb-1.5 block text-xs font-semibold text-slate-300">
                Full Name *
              </label>
              <input
                id="full_name"
                className="input-field"
                placeholder="Aarav Verma"
                {...register("full_name", {
                  required: "Full name is required",
                  minLength: { value: 2, message: "Minimum 2 characters" },
                })}
              />
              {errors.full_name && <p className="mt-1 text-xs text-rose-400">{errors.full_name.message}</p>}
            </div>

            <div>
              <label htmlFor="email" className="mb-1.5 block text-xs font-semibold text-slate-300">
                Email Address *
              </label>
              <input
                id="email"
                type="email"
                className="input-field"
                placeholder="aarav@college.edu"
                {...register("email", {
                  required: "Email is required",
                  pattern: { value: /^\S+@\S+\.\S+$/, message: "Enter a valid email" },
                })}
              />
              {errors.email && <p className="mt-1 text-xs text-rose-400">{errors.email.message}</p>}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="password" className="mb-1.5 block text-xs font-semibold text-slate-300">
                Password * (min 8 chars)
              </label>
              <input
                id="password"
                type="password"
                className="input-field"
                placeholder="••••••••"
                {...register("password", {
                  required: "Password is required",
                  minLength: { value: 8, message: "Minimum 8 characters" },
                })}
              />
              {errors.password && <p className="mt-1 text-xs text-rose-400">{errors.password.message}</p>}
            </div>

            <div>
              <label htmlFor="college_name" className="mb-1.5 block text-xs font-semibold text-slate-300">
                College / University
              </label>
              <input
                id="college_name"
                className="input-field"
                placeholder="National Institute of Technology"
                {...register("college_name")}
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="branch" className="mb-1.5 block text-xs font-semibold text-slate-300">
                Branch / Major
              </label>
              <input id="branch" className="input-field" placeholder="Computer Science" {...register("branch")} />
            </div>

            <div>
              <label htmlFor="academic_year" className="mb-1.5 block text-xs font-semibold text-slate-300">
                Academic Year
              </label>
              <select id="academic_year" className="input-field" {...register("academic_year")}>
                <option value="1st Year">1st Year</option>
                <option value="2nd Year">2nd Year</option>
                <option value="3rd Year">3rd Year</option>
                <option value="4th Year">4th Year</option>
                <option value="Graduate">Graduate</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="skills_text" className="mb-1.5 block text-xs font-semibold text-slate-300">
              Initial Technical Skills (Format: Skill: 0-100, comma separated)
            </label>
            <input
              id="skills_text"
              className="input-field"
              placeholder="Python: 70, SQL: 50, JavaScript: 60"
              {...register("skills_text")}
            />
          </div>

          <div>
            <p className="mb-2 text-xs font-semibold text-slate-300">Career Interests</p>
            <div className="flex flex-wrap gap-2">
              {POPULAR_INTERESTS.map((item) => {
                const active = selectedInterests.includes(item);
                return (
                  <button
                    key={item}
                    type="button"
                    onClick={() => toggleInterest(item)}
                    className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                      active
                        ? "border-indigo-500 bg-indigo-500/20 text-indigo-200"
                        : "border-slate-700 bg-navy-900 text-slate-400 hover:border-slate-500"
                    }`}
                  >
                    {item}
                  </button>
                );
              })}
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <UserPlus className="h-4 w-4" />}
            {submitting ? "Creating Account..." : "Register Student Account"}
          </button>

          <p className="text-center text-xs text-slate-400">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-blue-400 hover:text-blue-300">
              Sign in here
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
