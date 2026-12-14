import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  UserCheck,
  ClipboardCheck,
  Target,
  Compass,
  Map,
  TrendingUp,
  Users,
  Briefcase,
  BookOpen,
  LogOut,
  Menu,
  X,
  Sparkles,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const STUDENT_NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/profile", label: "Student Profile", icon: UserCheck },
  { to: "/assessments", label: "Skill Assessment", icon: ClipboardCheck },
  { to: "/skill-gap", label: "AI Skill Gap", icon: Target },
  { to: "/careers", label: "Career Matches", icon: Compass },
  { to: "/roadmap", label: "AI Roadmap", icon: Map },
  { to: "/progress", label: "Learning Progress", icon: TrendingUp },
];

const ADMIN_NAV = [
  { to: "/admin/dashboard", label: "Admin Overview", icon: LayoutDashboard },
  { to: "/admin/students", label: "Student Management", icon: Users },
  { to: "/admin/careers", label: "Career Management", icon: Briefcase },
  { to: "/admin/resources", label: "Learning Resources", icon: BookOpen },
];

export default function DashboardLayout({ mode = "student" }) {
  const { user, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = mode === "admin" ? ADMIN_NAV : STUDENT_NAV;

  const handleLogout = async () => {
    await logout();
    toast.info("Signed out safely.");
    navigate(mode === "admin" ? "/admin/login" : "/login");
  };

  return (
    <div className="flex min-h-screen bg-navy-950 text-slate-100">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-800/80 bg-navy-900/95 backdrop-blur-xl transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl gradient-primary shadow-glow">
              {mode === "admin" ? (
                <ShieldCheck className="h-5 w-5 text-white" />
              ) : (
                <Sparkles className="h-5 w-5 text-white" />
              )}
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-white">SkillGap AI</span>
              <span className="block text-[10px] font-semibold uppercase tracking-widest text-indigo-400">
                {mode === "admin" ? "Admin Console" : "Career Suite"}
              </span>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 overflow-y-auto px-3 py-5">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-blue-600/25 to-purple-600/20 text-white ring-1 ring-indigo-500/40"
                      : "text-slate-400 hover:bg-navy-800/70 hover:text-slate-100"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-4">
          <div className="mb-3 rounded-xl bg-navy-850 p-3 ring-1 ring-slate-800">
            <p className="truncate text-sm font-semibold text-white">{user?.full_name || "User"}</p>
            <p className="truncate text-xs text-slate-400">{user?.email}</p>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700/80 bg-navy-800 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-rose-500/40 hover:bg-rose-950/40 hover:text-rose-200"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-800/80 bg-navy-950/80 px-4 backdrop-blur-xl sm:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-800 bg-navy-900 p-2 text-slate-300 hover:bg-navy-800 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="hidden text-xs font-medium text-slate-400 sm:inline">
              JD CAP Winter School 2026 &bull; AI Career Intelligence Platform
            </span>
          </div>

          <div className="flex items-center gap-3">
            <span className="rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-300">
              {user?.role === "admin" ? "Administrator" : user?.academic_year || "Student"}
            </span>
          </div>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
