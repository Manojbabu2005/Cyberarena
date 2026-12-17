import { Link } from "react-router-dom";
import { BookOpen, Boxes, Flag, Users } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge } from "../../components/ui";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, StatCard, Table } from "../../components/ui";
import { PREVIEW_ADMIN_RECENT_USERS } from "../../data/mockPreviewData";

const STATS = [
  { label: "Total users", value: "1,248", caption: "+36 this week", icon: Users, bars: [30, 42, 55, 62] },
  { label: "Active courses", value: "34", caption: "6 draft", icon: BookOpen, bars: [50, 60, 55, 70] },
  { label: "Labs deployed", value: "118", caption: "12 running now", icon: Boxes, bars: [30, 45, 60, 75] },
  { label: "CTF challenges", value: "27", caption: "4 unsolved", icon: Flag, bars: [20, 40, 50, 45] },
];

const RECENT_USERS_COLUMNS = [
  { key: "name", header: "User" },
  { key: "role", header: "Role" },
  { key: "status", header: "Status" },
  { key: "joined", header: "Joined" },
];

const STATUS_BADGE = {
  Active: "success",
  Pending: "warning",
  Suspended: "danger",
};

const RECENT_USERS_ROWS = PREVIEW_ADMIN_RECENT_USERS.map((u) => ({
  id: u.id,
  name: u.name,
  role: <Badge variant={u.role === "suspended" ? "danger" : u.role === "student" ? "blue" : "neutral"}>{u.role}</Badge>,
  status: <Badge variant={STATUS_BADGE[u.status] || "neutral"} dot>{u.status}</Badge>,
  joined: u.joined,
}));

export function AdminDashboard() {
  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Admin console"
        title="Platform overview"
        description="High-level health, growth and governance metrics. Live analytics arrive in the Reports module."
      />

      <Alert variant="info" title="Admin Console UI Preview">
        Summary counts and user rows below are isolated preview fixtures pending Auth & Governance APIs.
      </Alert>

      <div className="ca-grid ca-grid-4">
        {STATS.map((s) => (
          <StatCard key={s.label} {...s} />
        ))}
      </div>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Recent signups</CardTitle>
            <CardDescription>Latest user activity requiring attention.</CardDescription>
          </div>
          <Link to="/app/admin/users" style={{ fontSize: "var(--ca-text-sm)" }}>
            Manage users →
          </Link>
        </CardHeader>
        <CardContent>
          <Table columns={RECENT_USERS_COLUMNS} rows={RECENT_USERS_ROWS} />
        </CardContent>
      </Card>
    </div>
  );
}