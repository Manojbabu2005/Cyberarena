/**
 * FILE: src/components/layout/navConfig.js
 *
 * PURPOSE:
 *   Sidebar menu definitions per workspace (student / instructor / admin)
 *   and `areaFromPath`, which decides the workspace from the current URL.
 *
 * NOTE:
 *   Menus only decide what is *shown*. Access is enforced by
 *   ProtectedRoute (UI) and by the Flask API (real security).
 */
import {
  Award,
  Bell,
  BookOpen,
  Boxes,
  ChartColumn,
  FileText,
  Flag,
  GraduationCap,
  LayoutDashboard,
  Mail,
  Megaphone,
  Network,
  Settings,
  Shield,
  TerminalSquare,
  Trophy,
  User,
  Users,
} from "lucide-react";

export const roleLabel = {
  student: "Student",
  instructor: "Instructor",
  admin: "Admin",
};

const baseIcon = LayoutDashboard;

export const NAV_SECTIONS = {
  student: [
    {
      label: "Overview",
      items: [
        { to: "/app/student", label: "Dashboard", icon: baseIcon, end: true },
        { to: "/app/student/learning-paths", label: "My Learning Paths", icon: GraduationCap },
        { to: "/app/student/courses", label: "Courses", icon: BookOpen },
        { to: "/app/student/workspace", label: "Learning Workspace", icon: TerminalSquare },
        { to: "/app/student/ctf", label: "CTF Challenges", icon: Flag },
        { to: "/app/student/analytics", label: "My Analytics", icon: ChartColumn },
      ],
    },
    {
      label: "Virtual Labs",
      items: [
        { to: "/app/student/practice-labs", label: "Practice Labs", icon: Boxes },
        { to: "/app/labs/current", label: "Current Lab", icon: TerminalSquare },
        { to: "/app/labs/results", label: "Lab Results", icon: Award },
      ],
    },
    {
      label: "Community",
      items: [
        { to: "/app/student/leaderboard", label: "Leaderboard", icon: Trophy },
        { to: "/app/student/achievements", label: "Achievements", icon: Award },
        { to: "/app/student/announcements", label: "Announcements", icon: Megaphone },
      ],
    },
    {
      label: "Account",
      items: [
        { to: "/app/student/profile", label: "My Profile", icon: User },
        { to: "/app/student/notifications", label: "Notifications", icon: Bell },
        { to: "/app/student/settings", label: "Settings", icon: Settings },
      ],
    },
  ],
  instructor: [
    {
      label: "Overview",
      items: [
        { to: "/app/instructor", label: "Dashboard", icon: baseIcon, end: true },
        { to: "/app/instructor/progress", label: "Student Progress", icon: ChartColumn },
      ],
    },
    {
      label: "Content",
      items: [
        { to: "/app/instructor/courses", label: "Courses", icon: BookOpen },
        { to: "/app/instructor/lessons", label: "Lessons", icon: FileText },
        { to: "/app/instructor/labs", label: "Labs", icon: Boxes },
        { to: "/app/instructor/challenges", label: "Challenges", icon: Flag },
        { to: "/app/instructor/announcements", label: "Announcements", icon: Megaphone },
      ],
    },
  ],
  admin: [
    {
      label: "Overview",
      items: [
        { to: "/app/admin", label: "Dashboard", icon: baseIcon, end: true },
        { to: "/app/admin/reports", label: "Reports & Analytics", icon: ChartColumn },
      ],
    },
    {
      label: "Governance",
      items: [
        { to: "/app/admin/users", label: "Users", icon: Users },
        { to: "/app/admin/courses", label: "Courses", icon: BookOpen },
        { to: "/app/admin/labs", label: "Labs", icon: Boxes },
        { to: "/app/admin/challenges", label: "Challenges", icon: Flag },
        { to: "/app/admin/achievements", label: "Achievements", icon: Award },
        { to: "/app/admin/announcements", label: "Announcements", icon: Megaphone },
        { to: "/app/admin/messages", label: "Contact Messages", icon: Mail },
      ],
    },
  ],
};

export const ROLE_GROUP_ICONS = {
  Overview: LayoutDashboard,
  "Virtual Labs": Network,
  Community: Users,
  Account: User,
  Content: FileText,
  Governance: Shield,
};

/** Workspace shown for a URL: /app/admin/* -> admin, /app/instructor/* -> instructor, else student. */
export function areaFromPath(pathname) {
  if (pathname.startsWith("/app/admin")) return "admin";
  if (pathname.startsWith("/app/instructor")) return "instructor";
  return "student";
}

/** Workspaces a user may open: everyone has the student area; staff roles add theirs. */
export function availableAreas(user) {
  const roles = user?.roles || [];
  const areas = ["student"];
  if (roles.includes("instructor") || roles.includes("admin")) areas.push("instructor");
  if (roles.includes("admin")) areas.push("admin");
  return areas;
}
