import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ProfileProvider } from './context/ProfileContext';
import { ApplicationTrackerProvider } from './context/ApplicationTrackerContext';
import { DashboardLayout } from './layouts/DashboardLayout';

import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { DashboardPage } from './pages/DashboardPage';
import { InternshipFinderPage } from './pages/InternshipFinderPage';
import { InternshipDetailPage } from './pages/InternshipDetailPage';
import { ApplicationTrackerPage } from './pages/ApplicationTrackerPage';
import { SkillGapPage } from './pages/SkillGapPage';
import { ProjectRecommendationsPage } from './pages/ProjectRecommendationsPage';
import { WhatIfSimulatorPage } from './pages/WhatIfSimulatorPage';
import { ProfilePage } from './pages/ProfilePage';
import { ResumeAnalyzerPage } from './pages/ResumeAnalyzerPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';

// Route Guard 1: Requires Authentication + Complete Student Profile
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, profileCompleted, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400 font-semibold text-sm">
        Verifying secure session...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (!profileCompleted) {
    return <Navigate to="/profile" state={{ from: location }} replace />;
  }

  return <DashboardLayout>{children}</DashboardLayout>;
};

// Route Guard 2: Requires Authentication (Accessible even with incomplete profile)
const AuthenticatedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400 font-semibold text-sm">
        Verifying secure session...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <DashboardLayout>{children}</DashboardLayout>;
};

// Route Guard 3: Requires Administrator Role
const AdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400 font-semibold text-sm">
        Verifying admin authorization...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (user?.role !== 'admin') {
    return <Navigate to="/dashboard" replace />;
  }

  return <DashboardLayout>{children}</DashboardLayout>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <ProfileProvider>
        <ApplicationTrackerProvider>
          <Router>
            <Routes>
              {/* PUBLIC ROUTES */}
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<Navigate to="/forgot-password" replace />} />

              {/* AUTHENTICATED PROFILE ROUTE */}
              <Route
                path="/profile"
                element={
                  <AuthenticatedRoute>
                    <ProfilePage />
                  </AuthenticatedRoute>
                }
              />

              {/* PROTECTED FEATURE ROUTES (Require Completed Profile) */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/internships"
                element={
                  <ProtectedRoute>
                    <InternshipFinderPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/internships/:id"
                element={
                  <ProtectedRoute>
                    <InternshipDetailPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/applications"
                element={
                  <ProtectedRoute>
                    <ApplicationTrackerPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/skill-gap"
                element={
                  <ProtectedRoute>
                    <SkillGapPage />
                  </ProtectedRoute>
                }
              />

            <Route
              path="/projects"
              element={
                <ProtectedRoute>
                  <ProjectRecommendationsPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/what-if"
              element={
                <ProtectedRoute>
                  <WhatIfSimulatorPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/resume-analyzer"
              element={
                <ProtectedRoute>
                  <ResumeAnalyzerPage />
                </ProtectedRoute>
              }
            />

            {/* ADMIN AUTHORIZATION ROUTE */}
            <Route
              path="/admin"
              element={
                <AdminRoute>
                  <AdminDashboardPage />
                </AdminRoute>
              }
            />

            {/* FALLBACK CATCH ALL */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </Router>
        </ApplicationTrackerProvider>
      </ProfileProvider>
    </AuthProvider>
  );
};

export default App;
