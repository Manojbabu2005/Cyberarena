/**
 * UI PREVIEW DATA ONLY (Foundation Phase)
 * ---------------------------------------------------------------------------
 * Strictly separated from live backend API data.
 * Used exclusively to render static UI previews on public catalog and
 * placeholder workspace screens until corresponding backend modules are built.
 */

export const PREVIEW_LEARNING_PATHS = [
  {
    id: "soc-analyst-l1",
    title: "SOC Analyst Level 1",
    level: "Beginner",
    modulesCount: 8,
    hours: 24,
    summary:
      "Build core defensive triage skills: log analysis, SIEM alerting, network traffic inspection, and incident escalation.",
    tags: ["Blue Team", "SIEM", "Wireshark"],
  },
  {
    id: "network-defence-foundations",
    title: "Network Security & Defence",
    level: "Intermediate",
    modulesCount: 10,
    hours: 32,
    summary:
      "Master TCP/IP, firewall policy design, IDS/IPS signatures, and segmented defensive network architectures.",
    tags: ["Networking", "Firewalls", "IDS/IPS"],
  },
  {
    id: "web-app-security",
    title: "Web Application Security",
    level: "Intermediate",
    modulesCount: 9,
    hours: 28,
    summary:
      "Understand OWASP Top 10 vulnerabilities, secure coding remediation, authentication hardening, and HTTP analysis.",
    tags: ["OWASP", "AppSec", "Remediation"],
  },
];

export const PREVIEW_COURSES = [
  {
    id: "net-101",
    title: "TCP/IP & Packet Analysis Fundamentals",
    path: "Network Security & Defence",
    level: "Beginner",
    lessons: 12,
    labs: 4,
    instructor: "Curriculum Preview",
  },
  {
    id: "linux-sec-101",
    title: "Linux Hardening & Shell Operations",
    path: "SOC Analyst Level 1",
    level: "Beginner",
    lessons: 14,
    labs: 6,
    instructor: "Curriculum Preview",
  },
  {
    id: "iam-201",
    title: "Authentication, JWT & Access Control Design",
    path: "Web Application Security",
    level: "Intermediate",
    lessons: 10,
    labs: 3,
    instructor: "Curriculum Preview",
  },
  {
    id: "dfir-202",
    title: "Incident Triage & Log Forensics",
    path: "SOC Analyst Level 1",
    level: "Intermediate",
    lessons: 11,
    labs: 5,
    instructor: "Curriculum Preview",
  },
];

export const PREVIEW_PRICING_TIERS = [
  {
    name: "Student Starter",
    price: "$0",
    period: "/month",
    description: "Core foundational lessons, introductory quizzes, and community leaderboards.",
    features: [
      "Public learning path previews",
      "Core security & networking modules",
      "Progress tracking & badges",
      "Guided introductory labs",
    ],
    highlighted: false,
  },
  {
    name: "Pro Learner",
    price: "$14",
    period: "/month",
    description: "Full access to isolated virtual labs, CTF challenges, and defensive tracks.",
    features: [
      "Unlimited isolated lab resets",
      "Browser-based Linux terminal access",
      "Full CTF challenge library",
      "Verified completion certificates",
    ],
    highlighted: true,
  },
  {
    name: "Academic & Teams",
    price: "Custom",
    period: "per cohort",
    description: "Instructor authoring tools, cohort analytics, and admin governance workflows.",
    features: [
      "Instructor course & lab builder",
      "Cohort progress & quiz analytics",
      "Role-based access & approval flows",
      "Dedicated lab resource quotas",
    ],
    highlighted: false,
  },
];

export const PREVIEW_PRACTICE_LABS = [
  {
    id: "lab-net-01",
    title: "Segmented Subnet & Port Inspection",
    category: "Network Defence",
    difficulty: "Beginner",
    estimatedMinutes: 35,
    summary: "Inspect isolated subnet hosts, verify open services, and review firewall rules.",
  },
  {
    id: "lab-lin-02",
    title: "Linux Service & SSH Hardening",
    category: "System Security",
    difficulty: "Intermediate",
    estimatedMinutes: 45,
    summary: "Audit running daemons, disable weak SSH configurations, and verify log trails.",
  },
];

export const PREVIEW_STUDENT_ACTIVITY = [
  { title: "Completed lab: Port scanning fundamentals", course: "TCP/IP & Packet Analysis", time: "2h ago" },
  { title: "Passed quiz: TCP handshake", course: "TCP/IP & Packet Analysis", time: "1d ago" },
  { title: "Earned badge: First blood", course: "CTF Challenges", time: "2d ago" },
  { title: "Started course: Linux Hardening", course: "SOC Analyst Level 1", time: "3d ago" },
];

export const PREVIEW_ADMIN_RECENT_USERS = [
  { id: 1, name: "Alice Chen", role: "student", status: "Active", joined: "2d ago" },
  { id: 2, name: "Marcus Reid", role: "instructor", status: "Pending", joined: "4d ago" },
  { id: 3, name: "Sara Khan", role: "student", status: "Active", joined: "1w ago" },
  { id: 4, name: "Diego Ortiz", role: "suspended", status: "Suspended", joined: "2w ago" },
];

export const PREVIEW_INSTRUCTOR_PROGRESS = [
  { id: 1, student: "Alice Chen", course: "TCP/IP Analysis", progress: 82, status: "On track" },
  { id: 2, student: "Marcus Reid", course: "Linux Hardening", progress: 45, status: "At risk" },
  { id: 3, student: "Sara Khan", course: "Incident Triage", progress: 60, status: "Stable" },
  { id: 4, student: "Diego Ortiz", course: "Web App Security", progress: 90, status: "On track" },
];
