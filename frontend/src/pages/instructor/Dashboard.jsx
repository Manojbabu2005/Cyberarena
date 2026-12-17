import { BookOpen, ChartColumn, Users } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge } from "../../components/ui";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, StatCard, Table } from "../../components/ui";
import { PREVIEW_INSTRUCTOR_PROGRESS } from "../../data/mockPreviewData";
import "./Dashboard.css";

const STATS = [
  { label: "Active learners", value: "486", caption: "+12 this week", icon: Users, bars: [40, 50, 55, 65] },
  { label: "My courses", value: "8", caption: "2 in draft", icon: BookOpen, bars: [30, 50, 60, 40] },
  { label: "Assignments", value: "64", caption: "18 awaiting grade", icon: ChartColumn, bars: [50, 60, 70, 55] },
  { label: "Avg. progress", value: "71%", caption: "across cohorts", icon: ChartColumn, bars: [40, 55, 65, 71] },
];

const PROGRESS_COLUMNS = [
  { key: "student", header: "Student" },
  { key: "course", header: "Course" },
  { key: "progress", header: "Progress" },
  { key: "status", header: "Status" },
];

const STATUS_BADGE = {
  "On track": "success",
  "At risk": "warning",
  Stable: "neutral",
};

const PROGRESS_ROWS = PREVIEW_INSTRUCTOR_PROGRESS.map((row) => ({
  id: row.id,
  student: row.student,
  course: row.course,
  progress: <ProgressBar value={row.progress} />,
  status: <Badge variant={STATUS_BADGE[row.status] || "neutral"}>{row.status}</Badge>,
}));

function ProgressBar({ value }) {
  return (
    <div className="ca-progress-mini">
      <div className="ca-progress-mini__bar">
        <span style={{ width: `${value}%` }} />
      </div>
      <span className="ca-progress-mini__value">{value}%</span>
    </div>
  );
}

export function InstructorDashboard() {
  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Instructor workspace"
        title="Teaching overview"
        description="Track your courses and learner progress. Authoring tools arrive in the Content module."
      />

      <Alert variant="info" title="Instructor Console UI Preview">
        Cohort statistics and student rows below are isolated preview fixtures pending Content & Analytics APIs.
      </Alert>

      <div className="ca-grid ca-grid-4">
        {STATS.map((s) => (
          <StatCard key={s.label} {...s} />
        ))}
      </div>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Learner progress</CardTitle>
            <CardDescription>How your cohorts are performing.</CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          <Table columns={PROGRESS_COLUMNS} rows={PROGRESS_ROWS} />
        </CardContent>
      </Card>
    </div>
  );
}