/**
 * FILE: src/App.jsx
 *
 * PURPOSE:
 *   The route table: which URL renders which page, wrapped in which layout
 *   and which guard. Also restores the login session once on start-up.
 *
 * ROUTE GROUPS:
 *   Public (PublicLayout)        /, /about, /courses, ...
 *   Auth (no layout)             /login, /register, /verify-email, ...
 *   App (AppLayout, logged in)   /app/student/*  any logged-in user
 *                                /app/labs/*     any logged-in user
 *                                /app/instructor/* instructor or admin
 *                                /app/admin/*    admin only
 *
 * CONNECTIONS:
 *   components/auth/ProtectedRoute.jsx (guards), store/slices/authSlice.js.
 */
import { useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import { PublicLayout } from "./components/layout/PublicLayout";
import { AppLayout } from "./components/layout/AppLayout";
import { ProtectedRoute } from "./components/auth/ProtectedRoute";
import { restoreSession } from "./store/slices/authSlice";

// Public pages
import { Home } from "./pages/public/Home";
import { About } from "./pages/public/About";
import { LearningPaths } from "./pages/public/LearningPaths";
import { Courses as PublicCourses } from "./pages/public/Courses";
import { Pricing } from "./pages/public/Pricing";
import { Contact } from "./pages/public/Contact";
import { CertificatePage } from "./pages/public/CertificatePage";
import { PathDetails } from "./pages/public/PathDetails";

// Auth pages
import { Login } from "./pages/auth/Login";
import { Register } from "./pages/auth/Register";
import { ForgotPassword } from "./pages/auth/ForgotPassword";
import { ResetPassword } from "./pages/auth/ResetPassword";
import { VerifyEmail } from "./pages/auth/VerifyEmail";

// Student pages
import { StudentDashboard } from "./pages/student/Dashboard";
import { MyLearningPaths } from "./pages/student/MyLearningPaths";
import { StudentCourses } from "./pages/student/Courses";
import { CourseDetails } from "./pages/student/CourseDetails";
import { CourseResume, LearningWorkspace, WorkspaceHome } from "./pages/student/LearningWorkspace";
import { PracticeLabs } from "./pages/student/PracticeLabs";
import { CtfChallenges } from "./pages/student/CtfChallenges";
import { ChallengeDetail } from "./pages/student/ChallengeDetail";
import { Leaderboard } from "./pages/student/Leaderboard";
import { Achievements } from "./pages/student/Achievements";
import { Announcements } from "./pages/student/Announcements";
import { LearnerProfile } from "./pages/student/LearnerProfile";
import { MyAnalytics } from "./pages/student/MyAnalytics";
import { MyProfile } from "./pages/student/MyProfile";
import { Notifications } from "./pages/student/Notifications";
import { Settings } from "./pages/student/Settings";
import { LabDetails } from "./pages/student/LabDetails";
import { CurrentLab, LabWorkspace } from "./pages/student/LabWorkspace";
import { NetworkView } from "./pages/student/NetworkView";
import { LabResults } from "./pages/student/LabResults";

import { AnnouncementManagement } from "./pages/shared/AnnouncementManagement";

// Admin pages
import { AchievementAdmin } from "./pages/admin/AchievementAdmin";
import { AdminDashboard } from "./pages/admin/Dashboard";
import { UserManagement } from "./pages/admin/UserManagement";
import { CourseManagement as AdminCourseManagement } from "./pages/admin/CourseManagement";
import { LabManagement as AdminLabManagement } from "./pages/admin/LabManagement";
import { ChallengeManagement as AdminChallengeManagement } from "./pages/admin/ChallengeManagement";
import { ReportsAnalytics } from "./pages/admin/ReportsAnalytics";

// Instructor pages
import { InstructorDashboard } from "./pages/instructor/Dashboard";
import { CourseManagement as InstructorCourseManagement } from "./pages/instructor/CourseManagement";
import { LessonManagement } from "./pages/instructor/LessonManagement";
import { LabManagement as InstructorLabManagement } from "./pages/instructor/LabManagement";
import { ChallengeManagement as InstructorChallengeManagement } from "./pages/instructor/ChallengeManagement";
import { StudentProgress } from "./pages/instructor/StudentProgress";

function AppIndexRedirect() {
  const role = useSelector((state) => state.auth.user?.primary_role) || "student";
  return <Navigate to={`/app/${role}`} replace />;
}

export default function App() {
  const dispatch = useDispatch();
  const authStatus = useSelector((state) => state.auth.status);

  useEffect(() => {
    if (authStatus === "idle") dispatch(restoreSession());
  }, [authStatus, dispatch]);

  return (
    <Routes>
      {/* Public site */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/learning-paths" element={<LearningPaths />} />
        <Route path="/courses" element={<PublicCourses />} />
        <Route path="/courses/:slug" element={<CourseDetails area="public" />} />
        <Route path="/learning-paths/:slug" element={<PathDetails area="public" />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/certificates" element={<CertificatePage />} />
        <Route path="/certificates/:code" element={<CertificatePage />} />
      </Route>

      {/* Auth */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/verify-email" element={<VerifyEmail />} />

      {/* Authenticated app shell */}
      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<AppIndexRedirect />} />

        {/* Student */}
        <Route path="student" element={<StudentDashboard />} />
        <Route path="student/learning-paths" element={<MyLearningPaths />} />
        <Route path="student/learning-paths/browse" element={<LearningPaths area="app" />} />
        <Route path="student/learning-paths/:slug" element={<PathDetails area="app" />} />
        <Route path="student/courses" element={<StudentCourses />} />
        <Route path="student/courses/:slug" element={<CourseDetails area="app" />} />
        <Route path="student/workspace" element={<WorkspaceHome />} />
        <Route path="student/learn/:slug" element={<CourseResume />} />
        <Route path="student/learn/:slug/lessons/:lessonId" element={<LearningWorkspace />} />
        <Route path="student/practice-labs" element={<PracticeLabs />} />
        <Route path="student/ctf" element={<CtfChallenges />} />
        <Route path="student/ctf/:slug" element={<ChallengeDetail />} />
        <Route path="student/leaderboard" element={<Leaderboard />} />
        <Route path="student/achievements" element={<Achievements />} />
        <Route path="student/announcements" element={<Announcements />} />
        <Route path="student/analytics" element={<MyAnalytics />} />
        <Route path="student/learners/:id" element={<LearnerProfile />} />
        <Route path="student/profile" element={<MyProfile />} />
        <Route path="student/notifications" element={<Notifications />} />
        <Route path="student/settings" element={<Settings />} />

        {/* Virtual labs */}
        <Route path="labs/current" element={<CurrentLab />} />
        <Route path="labs/results" element={<LabResults />} />
        <Route path="labs/:id" element={<LabDetails />} />
        <Route path="labs/:id/workspace" element={<LabWorkspace />} />
        <Route path="labs/:id/network" element={<NetworkView />} />
        <Route path="labs/:id/results" element={<LabResults />} />

        {/* Admin — admin role only */}
        <Route path="admin" element={<ProtectedRoute roles={["admin"]} />}>
          <Route index element={<AdminDashboard />} />
          <Route path="users" element={<UserManagement />} />
          <Route path="courses" element={<AdminCourseManagement />} />
          <Route path="labs" element={<AdminLabManagement />} />
          <Route path="challenges" element={<AdminChallengeManagement />} />
          <Route path="reports" element={<ReportsAnalytics />} />
          <Route path="achievements" element={<AchievementAdmin />} />
          <Route path="announcements" element={<AnnouncementManagement role="admin" />} />
        </Route>

        {/* Instructor — instructor or admin */}
        <Route path="instructor" element={<ProtectedRoute roles={["instructor", "admin"]} />}>
          <Route index element={<InstructorDashboard />} />
          <Route path="courses" element={<InstructorCourseManagement />} />
          <Route path="lessons" element={<LessonManagement />} />
          <Route path="labs" element={<InstructorLabManagement />} />
          <Route path="challenges" element={<InstructorChallengeManagement />} />
          <Route path="progress" element={<StudentProgress />} />
          <Route path="announcements" element={<AnnouncementManagement role="instructor" />} />
        </Route>
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}