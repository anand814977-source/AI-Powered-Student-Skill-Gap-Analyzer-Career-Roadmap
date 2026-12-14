import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck, LogIn, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { extractErrorMessage } from "../services/api";

export default function AdminLoginPage() {
  const { login, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const user = await login({ email, password });
      if (user.role !== "admin") {
        await logout();
        toast.error("Access denied: this portal requires an Administrator account.");
        return;
      }
      toast.success("Signed in to Administrator Console.");
      navigate("/admin/dashboard");
    } catch (err) {
      toast.error(extractErrorMessage(err, "Invalid administrator credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-navy-950 px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl gradient-primary shadow-glow">
            <ShieldCheck className="h-6 w-6 text-white" />
          </div>
          <h1 className="mt-4 text-2xl font-bold text-white">Administrator Portal</h1>
          <p className="mt-1 text-sm text-slate-400">Role-based access for SkillGap AI platform governance.</p>
        </div>

        <form onSubmit={handleSubmit} className="glass-card space-y-5 p-6 sm:p-8">
          <div>
            <label htmlFor="admin-email" className="mb-1.5 block text-xs font-semibold text-slate-300">
              Admin Email
            </label>
            <input
              id="admin-email"
              type="email"
              className="input-field"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@skillgap.edu"
              required
            />
          </div>

          <div>
            <label htmlFor="admin-password" className="mb-1.5 block text-xs font-semibold text-slate-300">
              Password
            </label>
            <input
              id="admin-password"
              type="password"
              className="input-field"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />}
            {submitting ? "Authenticating..." : "Sign In as Admin"}
          </button>

          <p className="text-center text-xs text-slate-400">
            <Link to="/login" className="hover:text-white">
              &larr; Back to Student Login
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
