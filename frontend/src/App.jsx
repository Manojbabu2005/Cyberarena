import { Routes, Route, Navigate } from "react-router-dom";
import { useSelector } from "react-redux";

import { PublicLayout } from "./components/layout/PublicLayout";
import { AppLayout } from "./components/layout/AppLayout";

// Public pages
import { Home } from "./pages/public/Home";
import { About } from "./pages/public/About";
import { LearningPaths } from "./pages/public/LearningPaths";
import { Courses as PublicCourses } from "./pages/public/Courses";
import { Pricing } from "./pages/public/Pricing";
import { Contact } from "./pages/public/Contact";

// Auth pages
import { Login } from "./pages/auth/Login";
import { Register } from "./pages/auth/Register";
import { ForgotPassword } from "./pages/auth/ForgotPassword";
import { ResetPassword } from "./pages/auth/ResetPassword";

// Student pages
import { StudentDashboard } from "./pages/student/Dashboard";
import { MyLearningPaths } from "./pages/student/MyLearningPaths";
import { StudentCourses } from "./pages/student/Courses";
import { CourseDetails } from "./pages/student/CourseDetails";
import { LearningWorkspace } from "./pages/student/LearningWorkspace";
import { PracticeLabs } from "./pages/student/PracticeLabs";
import { CtfChallenges } from "./pages/student/CtfChallenges";
import { Leaderboard } from "./pages/student/Leaderboard";
import { Achievements } from "./pages/student/Achievements";
import { MyProfile } from "./pages/student/MyProfile";
import { Settings } from "./pages/student/Settings";
import { LabDetails } from "./pages/student/LabDetails";
import { LabWorkspace } from "./pages/student/LabWorkspace";
import { NetworkView } from "./pages/student/NetworkView";
import { LabResults } from "./pages/student/LabResults";

// Admin pages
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
  const role = useSelector((state) => state.auth.user?.role) || "student";
  return <Navigate to={`/app/${role}`} replace />;
}

export default function App() {
  return (
    <Routes>
      {/* Public site */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/learning-paths" element={<LearningPaths />} />
        <Route path="/courses" element={<PublicCourses />} />
        <Route path="/pricing" element={<Pricing />} />
        <Route path="/contact" element={<Contact />} />
      </Route>

      {/* Auth */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />

      {/* Authenticated app shell */}
      <Route path="/app" element={<AppLayout />}>
        <Route index element={<AppIndexRedirect />} />

        {/* Student */}
        <Route path="student" element={<StudentDashboard />} />
        <Route path="student/learning-paths" element={<MyLearningPaths />} />
        <Route path="student/courses" element={<StudentCourses />} />
        <Route path="student/courses/:id" element={<CourseDetails />} />
        <Route path="student/workspace" element={<LearningWorkspace />} />
        <Route path="student/practice-labs" element={<PracticeLabs />} />
        <Route path="student/ctf" element={<CtfChallenges />} />
        <Route path="student/leaderboard" element={<Leaderboard />} />
        <Route path="student/achievements" element={<Achievements />} />
        <Route path="student/profile" element={<MyProfile />} />
        <Route path="student/settings" element={<Settings />} />

        {/* Virtual labs */}
        <Route path="labs/:id" element={<LabDetails />} />
        <Route path="labs/:id/workspace" element={<LabWorkspace />} />
        <Route path="labs/:id/network" element={<NetworkView />} />
        <Route path="labs/:id/results" element={<LabResults />} />

        {/* Admin */}
        <Route path="admin" element={<AdminDashboard />} />
        <Route path="admin/users" element={<UserManagement />} />
        <Route path="admin/courses" element={<AdminCourseManagement />} />
        <Route path="admin/labs" element={<AdminLabManagement />} />
        <Route path="admin/challenges" element={<AdminChallengeManagement />} />
        <Route path="admin/reports" element={<ReportsAnalytics />} />

        {/* Instructor */}
        <Route path="instructor" element={<InstructorDashboard />} />
        <Route path="instructor/courses" element={<InstructorCourseManagement />} />
        <Route path="instructor/lessons" element={<LessonManagement />} />
        <Route path="instructor/labs" element={<InstructorLabManagement />} />
        <Route path="instructor/challenges" element={<InstructorChallengeManagement />} />
        <Route path="instructor/progress" element={<StudentProgress />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}