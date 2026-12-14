import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { AdminRoute, StudentRoute } from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";

import LandingPage from "./pages/LandingPage";
import RegisterPage from "./pages/RegisterPage";
import LoginPage from "./pages/LoginPage";
import StudentDashboardPage from "./pages/StudentDashboardPage";
import StudentProfilePage from "./pages/StudentProfilePage";
import SkillAssessmentPage from "./pages/SkillAssessmentPage";
import AssessmentResultPage from "./pages/AssessmentResultPage";
import SkillGapPage from "./pages/SkillGapPage";
import CareerRecommendationsPage from "./pages/CareerRecommendationsPage";
import CareerDetailsPage from "./pages/CareerDetailsPage";
import CareerRoadmapPage from "./pages/CareerRoadmapPage";
import LearningProgressPage from "./pages/LearningProgressPage";
import AdminLoginPage from "./pages/AdminLoginPage";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import StudentManagementPage from "./pages/StudentManagementPage";
import CareerManagementPage from "./pages/CareerManagementPage";
import ResourceManagementPage from "./pages/ResourceManagementPage";

export function AppRoutes() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/admin/login" element={<AdminLoginPage />} />

      {/* Protected Student Routes */}
      <Route element={<StudentRoute />}>
        <Route element={<DashboardLayout mode="student" />}>
          <Route path="/dashboard" element={<StudentDashboardPage />} />
          <Route path="/profile" element={<StudentProfilePage />} />
          <Route path="/assessments" element={<SkillAssessmentPage />} />
          <Route path="/assessments/results/:id" element={<AssessmentResultPage />} />
          <Route path="/skill-gap" element={<SkillGapPage />} />
          <Route path="/careers" element={<CareerRecommendationsPage />} />
          <Route path="/careers/:id" element={<CareerDetailsPage />} />
          <Route path="/roadmap" element={<CareerRoadmapPage />} />
          <Route path="/progress" element={<LearningProgressPage />} />
        </Route>
      </Route>

      {/* Protected Admin Routes */}
      <Route element={<AdminRoute />}>
        <Route element={<DashboardLayout mode="admin" />}>
          <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
          <Route path="/admin/students" element={<StudentManagementPage />} />
          <Route path="/admin/careers" element={<CareerManagementPage />} />
          <Route path="/admin/resources" element={<ResourceManagementPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
