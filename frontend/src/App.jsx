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
import { Suspense, lazy, useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import { PublicLayout } from "./components/layout/PublicLayout";
import { AppLayout } from "./components/layout/AppLayout";
import { ProtectedRoute } from "./components/auth/ProtectedRoute";
import { RouteEffects } from "./components/layout/RouteEffects";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Spinner } from "./components/ui";
import { restoreSession } from "./store/slices/authSlice";
import { Home } from "./pages/public/Home";
import { Login } from "./pages/auth/Login";
import { NotFound } from "./pages/NotFound";

/** A page whose code is downloaded when it is first opened. Keeps the first visit small. */
const page = (load, name) => lazy(() => load().then((module) => ({ default: module[name] })));

// Public pages
const About = page(() => import("./pages/public/About"), "About");
const LearningPaths = page(() => import("./pages/public/LearningPaths"), "LearningPaths");
const PublicCourses = page(() => import("./pages/public/Courses"), "Courses");
const Pricing = page(() => import("./pages/public/Pricing"), "Pricing");
const Contact = page(() => import("./pages/public/Contact"), "Contact");
const CertificatePage = page(() => import("./pages/public/CertificatePage"), "CertificatePage");
const PathDetails = page(() => import("./pages/public/PathDetails"), "PathDetails");

// Auth pages
const Register = page(() => import("./pages/auth/Register"), "Register");
const ForgotPassword = page(() => import("./pages/auth/ForgotPassword"), "ForgotPassword");
const ResetPassword = page(() => import("./pages/auth/ResetPassword"), "ResetPassword");
const VerifyEmail = page(() => import("./pages/auth/VerifyEmail"), "VerifyEmail");

// Student pages
const StudentDashboard = page(() => import("./pages/student/Dashboard"), "StudentDashboard");
const MyLearningPaths = page(() => import("./pages/student/MyLearningPaths"), "MyLearningPaths");
const StudentCourses = page(() => import("./pages/student/Courses"), "StudentCourses");
const CourseDetails = page(() => import("./pages/student/CourseDetails"), "CourseDetails");
const CourseResume = page(() => import("./pages/student/LearningWorkspace"), "CourseResume");
const LearningWorkspace = page(() => import("./pages/student/LearningWorkspace"), "LearningWorkspace");
const WorkspaceHome = page(() => import("./pages/student/LearningWorkspace"), "WorkspaceHome");
const PracticeLabs = page(() => import("./pages/student/PracticeLabs"), "PracticeLabs");
const CtfChallenges = page(() => import("./pages/student/CtfChallenges"), "CtfChallenges");
const ChallengeDetail = page(() => import("./pages/student/ChallengeDetail"), "ChallengeDetail");
const Leaderboard = page(() => import("./pages/student/Leaderboard"), "Leaderboard");
const Achievements = page(() => import("./pages/student/Achievements"), "Achievements");
const Announcements = page(() => import("./pages/student/Announcements"), "Announcements");
const LearnerProfile = page(() => import("./pages/student/LearnerProfile"), "LearnerProfile");
const MyAnalytics = page(() => import("./pages/student/MyAnalytics"), "MyAnalytics");
const MyProfile = page(() => import("./pages/student/MyProfile"), "MyProfile");
const Notifications = page(() => import("./pages/student/Notifications"), "Notifications");
const Settings = page(() => import("./pages/student/Settings"), "Settings");
const LabDetails = page(() => import("./pages/student/LabDetails"), "LabDetails");
const CurrentLab = page(() => import("./pages/student/LabWorkspace"), "CurrentLab");
const LabWorkspace = page(() => import("./pages/student/LabWorkspace"), "LabWorkspace");
const NetworkView = page(() => import("./pages/student/NetworkView"), "NetworkView");
const LabResults = page(() => import("./pages/student/LabResults"), "LabResults");

const AnnouncementManagement = page(() => import("./pages/shared/AnnouncementManagement"), "AnnouncementManagement");

// Admin pages
const AchievementAdmin = page(() => import("./pages/admin/AchievementAdmin"), "AchievementAdmin");
const ContactMessages = page(() => import("./pages/admin/ContactMessages"), "ContactMessages");
const AdminDashboard = page(() => import("./pages/admin/Dashboard"), "AdminDashboard");
const UserManagement = page(() => import("./pages/admin/UserManagement"), "UserManagement");
const AdminCourseManagement = page(() => import("./pages/admin/CourseManagement"), "CourseManagement");
const AdminLabManagement = page(() => import("./pages/admin/LabManagement"), "LabManagement");
const AdminChallengeManagement = page(() => import("./pages/admin/ChallengeManagement"), "ChallengeManagement");
const ReportsAnalytics = page(() => import("./pages/admin/ReportsAnalytics"), "ReportsAnalytics");

// Instructor pages
const InstructorDashboard = page(() => import("./pages/instructor/Dashboard"), "InstructorDashboard");
const InstructorCourseManagement = page(() => import("./pages/instructor/CourseManagement"), "CourseManagement");
const LessonManagement = page(() => import("./pages/instructor/LessonManagement"), "LessonManagement");
const InstructorLabManagement = page(() => import("./pages/instructor/LabManagement"), "LabManagement");
const InstructorChallengeManagement = page(() => import("./pages/instructor/ChallengeManagement"), "ChallengeManagement");
const StudentProgress = page(() => import("./pages/instructor/StudentProgress"), "StudentProgress");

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
    <ErrorBoundary>
      <RouteEffects />
      <Suspense fallback={<Spinner fullPage label="Loading page…" />}>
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
            <Route path="*" element={<NotFound />} />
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
              <Route path="messages" element={<ContactMessages />} />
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
            <Route path="*" element={<NotFound home="/app" />} />
          </Route>
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}