import { Link } from "react-router-dom";
import { useSelector } from "react-redux";
import {
  ArrowRight,
  Award,
  BookOpen,
  Boxes,
  Flame,
  Flag,
  Trophy,
} from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge } from "../../components/ui";
import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle, StatCard } from "../../components/ui";
import { PREVIEW_STUDENT_ACTIVITY } from "../../data/mockPreviewData";
import "./Dashboard.css";

const STATS = [
  { label: "Course progress", value: "68%", caption: "3 active courses", icon: BookOpen, bars: [40, 55, 70, 68] },
  { label: "Labs completed", value: "14", caption: "+2 this week", icon: Boxes, bars: [20, 35, 45, 60] },
  { label: "CTF points", value: "1,240", caption: "Top 5% this month", icon: Flag, bars: [30, 50, 65, 80] },
  { label: "Achievements", value: "9", caption: "2 more to next badge", icon: Award, bars: [40, 40, 60, 45] },
];

export function StudentDashboard() {
  const user = useSelector((state) => state.auth.user);

  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Student workspace"
        title={`Welcome back, ${user?.full_name || "Learner"}`}
        description="Pick up where you left off and continue building your defence skills."
        actions={
          <Link to="/app/student/practice-labs">
            <Button>
              Start a lab <ArrowRight size={16} />
            </Button>
          </Link>
        }
      />

      <Alert variant="info" title="Dashboard UI Preview">
        Metrics and activity below use isolated preview data. Real learner progress and
        enrolments will connect in the Auth & Courses modules.
      </Alert>

      <div className="ca-grid ca-grid-4">
        {STATS.map((s) => (
          <StatCard key={s.label} {...s} />
        ))}
      </div>

      <div className="ca-dash-grid">
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Recent activity</CardTitle>
              <CardDescription>Your latest progress across the platform.</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <ul className="ca-dash-list">
              {PREVIEW_STUDENT_ACTIVITY.map((a) => (
                <li key={a.title} className="ca-dash-list__item">
                  <div>
                    <div className="ca-dash-list__title">{a.title}</div>
                    <div className="ca-dash-list__meta">{a.course}</div>
                  </div>
                  <span className="ca-dash-list__time">{a.time}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Streak & leaderboard</CardTitle>
              <CardDescription>Keep the momentum going.</CardDescription>
            </div>
          </CardHeader>
          <CardContent className="ca-dash-stats-mini">
            <div className="ca-dash-stat-mini">
              <Flame size={20} className="ca-dash-stat-mini__icon" />
              <div>
                <div className="ca-dash-stat-mini__value">7-day streak</div>
                <div className="ca-dash-stat-mini__label">Keep it up!</div>
              </div>
            </div>
            <div className="ca-dash-stat-mini">
              <Trophy size={20} className="ca-dash-stat-mini__icon" />
              <div>
                <div className="ca-dash-stat-mini__value">Rank #42</div>
                <div className="ca-dash-stat-mini__label">of 1,200 learners</div>
              </div>
            </div>
            <Link to="/app/student/leaderboard">
              <Button variant="ghost" size="sm" fullWidth>
                View leaderboard <ArrowRight size={15} />
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Continue learning</CardTitle>
            <CardDescription>Jump back into your most recent course.</CardDescription>
          </div>
          <Badge variant="blue">In progress</Badge>
        </CardHeader>
        <CardContent>
          <div className="ca-dash-continue">
            <div>
              <div className="ca-dash-continue__path">Network Security & Defence</div>
              <div className="ca-dash-continue__course">TCP/IP & Packet Analysis Fundamentals</div>
              <div className="ca-dash-continue__progress">
                <div className="ca-dash-continue__bar">
                  <span style={{ width: "68%" }} />
                </div>
                <span className="ca-dash-continue__pct">68%</span>
              </div>
            </div>
            <Link to="/app/student/courses">
              <Button>Resume course</Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}