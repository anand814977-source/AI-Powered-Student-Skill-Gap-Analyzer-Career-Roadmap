import React from "react";
import { Link } from "react-router-dom";
import {
  Sparkles,
  Target,
  Compass,
  Map,
  ClipboardCheck,
  ShieldCheck,
  ArrowRight,
  BrainCircuit,
  Layers,
  Workflow,
} from "lucide-react";

const FEATURES = [
  {
    icon: ClipboardCheck,
    title: "13-Domain Skill Assessments",
    desc: "Timed, difficulty-tiered evaluations across Python, Java, C++, SQL, AI/ML, DSA, Web Dev, and Communication with real deterministic scoring.",
  },
  {
    icon: Target,
    title: "AI Skill Gap Analyzer",
    desc: "Compare verified assessment scores against industry role benchmarks, paired with RAG-grounded Google Gemini improvement strategies.",
  },
  {
    icon: Compass,
    title: "Transparent Career Matching",
    desc: "Data-backed compatibility across 7 tech careers combining verified skills, academic branch, and career interests.",
  },
  {
    icon: Map,
    title: "Personalized 3-Tier Roadmaps",
    desc: "Beginner, Intermediate, and Advanced milestones with weekly goals, curated courses, capstone projects, and live progress tracking.",
  },
  {
    icon: BrainCircuit,
    title: "Gemini + MongoDB Vector RAG",
    desc: "Semantic knowledge retrieval from career guides and resources ensures every AI explanation cites verified domain context.",
  },
  {
    icon: Workflow,
    title: "n8n, MCP & OpenClaw Ready",
    desc: "Production automation webhooks, an official Model Context Protocol (MCP) server with 6 tools, and OpenClaw workflow integration.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-navy-950 text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl gradient-primary shadow-glow">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-bold tracking-tight text-white">SkillGap AI</span>
          </Link>

          <div className="flex items-center gap-3">
            <Link to="/admin/login" className="hidden text-xs font-medium text-slate-400 hover:text-white sm:inline">
              Admin Portal
            </Link>
            <Link to="/login" className="btn-secondary px-4 py-2 text-xs sm:text-sm">
              Sign In
            </Link>
            <Link to="/register" className="btn-primary px-4 py-2 text-xs sm:text-sm">
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden px-4 pb-20 pt-16 sm:px-8 sm:pt-24">
        <div className="pointer-events-none absolute -top-24 left-1/2 h-96 w-[44rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-blue-600/20 via-indigo-600/20 to-purple-600/20 blur-3xl" />

        <div className="relative mx-auto max-w-5xl text-center">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-4 py-1.5 text-xs font-semibold text-indigo-300">
            <Layers className="h-3.5 w-3.5" />
            JD CAP Winter School 2026 &bull; Full-Stack AI Career Platform
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl">
            Bridge Your{" "}
            <span className="bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400 bg-clip-text text-transparent">
              Technical Skill Gaps
            </span>{" "}
            with Precision AI
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Assess your real engineering proficiency across 13 core domains, quantify exact readiness gaps
            against top tech careers, and execute a personalized Gemini-powered learning roadmap.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link to="/register" className="btn-primary px-6 py-3 text-base">
              Start Free Student Account
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/login" className="btn-secondary px-6 py-3 text-base">
              Student Login
            </Link>
          </div>

          {/* Highlight strip */}
          <div className="mx-auto mt-14 grid max-w-3xl grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              { value: "13", label: "Skill Assessments" },
              { value: "7", label: "Target Tech Careers" },
              { value: "RAG + Gemini", label: "Grounded AI Coach" },
              { value: "6 Tools", label: "MCP & n8n Ready" },
            ].map((item) => (
              <div key={item.label} className="glass-card px-4 py-4 text-center">
                <p className="text-xl font-bold text-white">{item.value}</p>
                <p className="mt-1 text-xs text-slate-400">{item.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 pb-24 sm:px-8">
        <div className="mb-12 text-center">
          <h2 className="text-2xl font-bold text-white sm:text-3xl">
            Built as a Production Engineering Platform
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Every score, gap metric, compatibility ranking, and roadmap task is computed and persisted end-to-end.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <div key={feat.title} className="glass-card p-6 transition hover:-translate-y-1 hover:border-indigo-500/40">
                <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600/25 to-purple-600/25 text-blue-400 ring-1 ring-indigo-500/30">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-lg font-semibold text-white">{feat.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{feat.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-navy-900/60 py-8 text-center text-xs text-slate-400">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-8">
          <p>SkillGap AI &mdash; AI-Powered Student Skill Gap Analyzer &amp; Career Roadmap</p>
          <div className="flex items-center gap-4">
            <Link to="/login" className="hover:text-white">Student Login</Link>
            <Link to="/register" className="hover:text-white">Register</Link>
            <Link to="/admin/login" className="flex items-center gap-1 hover:text-white">
              <ShieldCheck className="h-3.5 w-3.5" /> Admin
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
