import React from "react";
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  AreaChart,
  Area,
} from "recharts";

const TOOLTIP_STYLE = {
  backgroundColor: "#0F172A",
  borderColor: "#334155",
  borderRadius: "12px",
  color: "#F8FAFC",
  fontSize: "12px",
};

export function SkillRadarChart({ data = [] }) {
  if (!data.length) {
    return <p className="py-12 text-center text-sm text-slate-400">Complete an assessment or run Skill Gap Analysis to populate your skill radar.</p>;
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data}>
          <PolarGrid stroke="#334155" />
          <PolarAngleAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fill: "#64748B", fontSize: 10 }} />
          <Radar name="Current" dataKey="current" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.45} />
          <Radar name="Required" dataKey="required" stroke="#A855F7" fill="#A855F7" fillOpacity={0.2} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function CareerCompatibilityChart({ data = [] }) {
  if (!data.length) {
    return <p className="py-12 text-center text-sm text-slate-400">No career compatibility metrics computed yet.</p>;
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 20, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
          <XAxis type="number" domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
          <YAxis type="category" dataKey="career" width={130} tick={{ fill: "#E2E8F0", fontSize: 11 }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Bar dataKey="compatibility" name="Match %" fill="#6366F1" radius={[0, 8, 8, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function AssessmentPerformanceChart({ data = [] }) {
  if (!data.length) {
    return <p className="py-12 text-center text-sm text-slate-400">No assessments submitted yet. Take your first assessment to see real trends.</p>;
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.5} />
              <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
          <XAxis dataKey="category" tick={{ fill: "#94A3B8", fontSize: 11 }} />
          <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Area type="monotone" dataKey="score" name="Score %" stroke="#60A5FA" fill="url(#scoreGrad)" strokeWidth={2.5} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function LearningProgressChart({ data = [] }) {
  if (!data.length) {
    return <p className="py-12 text-center text-sm text-slate-400">Generate a career roadmap to track level-wise task completion.</p>;
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
          <XAxis dataKey="level" tick={{ fill: "#CBD5E1", fontSize: 12 }} />
          <YAxis allowDecimals={false} tick={{ fill: "#94A3B8", fontSize: 11 }} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend />
          <Bar dataKey="completed" name="Completed Tasks" stackId="a" fill="#10B981" radius={[0, 0, 0, 0]} />
          <Bar dataKey="remaining" name="Remaining Tasks" stackId="a" fill="#334155" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
