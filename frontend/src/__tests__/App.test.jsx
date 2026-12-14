import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi, beforeEach } from "vitest";

import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import { authAPI, studentAPI, aiAPI } from "../services/api";

function renderAt(initialRoute) {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe("SkillGap AI Frontend Test Suite", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
    vi.spyOn(aiAPI, "status").mockResolvedValue({
      data: { gemini: { status: "NOT_CONFIGURED" }, database: { status: "NOT_CONFIGURED" } },
    });
  });

  it("renders the Landing Page with key platform links", () => {
    renderAt("/");
    expect(screen.getByText(/Bridge Your/i)).toBeInTheDocument();
    expect(screen.getByText(/13-Domain Skill Assessments/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start Free Student Account/i })).toBeInTheDocument();
  });

  it("validates registration form fields and submits to backend API", async () => {
    const user = userEvent.setup();
    const regSpy = vi.spyOn(authAPI, "register").mockResolvedValue({
      data: {
        access_token: "jwt-token",
        user: {
          id: "u1",
          full_name: "Priya Nair",
          email: "priya@college.edu",
          role: "student",
          college_name: "NIT",
          branch: "CS",
          academic_year: "3rd Year",
        },
      },
    });
    vi.spyOn(authAPI, "me").mockResolvedValue({
      data: { id: "u1", full_name: "Priya Nair", email: "priya@college.edu", role: "student" },
    });
    vi.spyOn(studentAPI, "getDashboard").mockResolvedValue({
      data: {
        student: { full_name: "Priya Nair", college_name: "NIT", branch: "CS", academic_year: "3rd Year" },
        stats: {
          total_skills_assessed: 0,
          total_assessments_taken: 0,
          overall_skill_score: 0,
          skill_gap_percentage: 0,
          top_career_compatibility: 55,
          learning_progress: 0,
          completed_tasks: 0,
          pending_tasks: 0,
          total_tasks: 0,
        },
        recommended_careers: [],
        assessment_history: [],
        charts: { skill_radar: [], assessment_performance: [], career_compatibility: [], learning_progress: [] },
      },
    });

    renderAt("/register");
    await user.type(screen.getByLabelText(/Full Name/i), "Priya Nair");
    await user.type(screen.getByLabelText(/Email Address/i), "priya@college.edu");
    await user.type(screen.getByLabelText(/Password/i), "Password@123");
    await user.click(screen.getByRole("button", { name: /Register Student Account/i }));

    await waitFor(() => {
      expect(regSpy).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText(/Welcome back, Priya Nair/i)).toBeInTheDocument();
  });

  it("redirects unauthenticated users away from protected student dashboard", async () => {
    renderAt("/dashboard");
    expect(await screen.findByRole("heading", { name: /Student Login/i })).toBeInTheDocument();
  });

  it("blocks student role from accessing admin dashboard route", async () => {
    localStorage.setItem("skillgap_token", "student-jwt");
    localStorage.setItem(
      "skillgap_user",
      JSON.stringify({ id: "u1", full_name: "Student", email: "s@edu.in", role: "student" })
    );
    vi.spyOn(authAPI, "me").mockResolvedValue({
      data: { id: "u1", full_name: "Student", email: "s@edu.in", role: "student" },
    });
    vi.spyOn(studentAPI, "getDashboard").mockResolvedValue({
      data: {
        student: { full_name: "Student" },
        stats: {
          total_skills_assessed: 1,
          total_assessments_taken: 1,
          overall_skill_score: 80,
          skill_gap_percentage: 20,
          top_career_compatibility: 75,
          learning_progress: 0,
          completed_tasks: 0,
          pending_tasks: 0,
          total_tasks: 0,
        },
        recommended_careers: [],
        assessment_history: [],
        charts: { skill_radar: [], assessment_performance: [], career_compatibility: [], learning_progress: [] },
      },
    });

    renderAt("/admin/dashboard");
    expect(await screen.findByText(/Welcome back, Student/i)).toBeInTheDocument();
  });

  it("displays an error toast when login fails with invalid credentials", async () => {
    const user = userEvent.setup();
    vi.spyOn(authAPI, "login").mockRejectedValue({
      response: { data: { detail: "Invalid email or password." } },
    });

    renderAt("/login");
    await user.type(screen.getByLabelText(/Email Address/i), "bad@college.edu");
    await user.type(screen.getByLabelText(/Password/i), "WrongPass123");
    await user.click(screen.getByRole("button", { name: /Sign In/i }));

    expect(await screen.findByText(/Invalid email or password\./i)).toBeInTheDocument();
  });
});
