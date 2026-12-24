/**
 * FILE: src/pages/student/Dashboard.jsx
 *
 * PURPOSE:
 *   Student dashboard (spec page 11, Phase 4). Everything shown comes from
 *   GET /me/dashboard — no preview data:
 *     welcome · statistics · learning activity (14 days) · streak ·
 *     continue learning · course progress · recent activity ·
 *     recommended courses · recent notifications ·
 *     CTF points, rank and recent challenges (Phase 5) ·
 *     open lab and recent lab results (Phase 6).
 *   Announcements, level and badges come from Phase 8.
 */
import { Link } from "react-router-dom";
import { useSelector } from "react-redux";
import { ArrowRight, Award, Bell, BookOpen, Boxes, CheckCircle2, Clock, Flag, Flame, GraduationCap, HelpCircle, Megaphone, Trophy } from "lucide-react";

import { LevelCard } from "../../components/gamification/Badges";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, EmptyState, ProgressBar, Spinner, StatCard } from "../../components/ui";
import { DifficultyBadge } from "../../components/learning/CourseCard";
import { account, timeAgo } from "../../services/accountService";
import { formatMinutes } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";
import "./Dashboard.css";

const ACTIVITY_ICON = {
  lesson_completed: CheckCircle2,
  challenge_solved: Flag,
  lab_completed: Boxes,
  quiz_passed: HelpCircle,
  quiz_attempted: HelpCircle,
  enrolled: BookOpen,
  course_completed: GraduationCap,
};

function plural(n, word) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function ActivityChart({ days }) {
  const max = Math.max(1, ...days.map((d) => d.lessons + d.quizzes));
  const total = days.reduce((sum, d) => sum + d.lessons + d.quizzes, 0);
  return (
    <figure className="ca-activity" aria-label={`Learning activity, last ${days.length} days: ${total} actions`}>
      <div className="ca-activity__bars">
        {days.map((d) => {
          const label = new Date(`${d.date}T00:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric" });
          return (
            <div key={d.date} className="ca-activity__day" title={`${label}: ${plural(d.lessons, "lesson")}, ${plural(d.quizzes, "quiz attempt")}`}>
              <div className="ca-activity__stack">
                <span className="ca-activity__seg ca-activity__seg--quiz" style={{ height: `${(d.quizzes / max) * 100}%` }} />
                <span className="ca-activity__seg ca-activity__seg--lesson" style={{ height: `${(d.lessons / max) * 100}%` }} />
              </div>
              <span className="ca-activity__label" aria-hidden="true">{label.split(" ")[0].slice(0, 2)}</span>
            </div>
          );
        })}
      </div>
      <figcaption className="ca-activity__legend">
        <span><i className="ca-activity__key ca-activity__key--lesson" /> Lessons completed</span>
        <span><i className="ca-activity__key ca-activity__key--quiz" /> Quiz attempts</span>
      </figcaption>
      <table className="ca-sr-only">
        <caption>Daily learning activity</caption>
        <thead><tr><th>Date</th><th>Lessons</th><th>Quiz attempts</th></tr></thead>
        <tbody>{days.map((d) => <tr key={d.date}><td>{d.date}</td><td>{d.lessons}</td><td>{d.quizzes}</td></tr>)}</tbody>
      </table>
    </figure>
  );
}

export function StudentDashboard() {
  const user = useSelector((state) => state.auth.user);
  const { data: dash, error, loading, reload } = useAsync(() => account.dashboard(), []);

  const firstName = user?.full_name?.split(" ")[0] || "learner";
  const resume = dash?.resume;
  const resumeLink = resume ? `/app/student/learn/${resume.course_slug}/lessons/${resume.lesson_id}` : "/app/student/courses";

  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Student workspace"
        title={`Welcome back, ${firstName}`}
        description={resume ? `Continue with ${resume.course_title}.` : "Enrol in a course to start tracking your progress."}
        actions={
          <Link to={resumeLink}>
            <Button>{resume ? "Continue learning" : "Browse courses"} <ArrowRight size={16} aria-hidden="true" /></Button>
          </Link>
        }
      />

      {error && (
        <Alert variant="error" title="Could not load your dashboard">
          {error.message} <Button size="sm" variant="outline" onClick={reload}>Retry</Button>
        </Alert>
      )}
      {loading && !dash && <Spinner label="Loading your dashboard…" />}

      {dash && <DashboardBody dash={dash} />}
    </div>
  );
}

function DashboardBody({ dash }) {
  const { stats, streak } = dash;
  const lastWeek = dash.activity.slice(-7).map((d) => d.lessons + d.quizzes);
  const weekMax = Math.max(1, ...lastWeek);

  return (
    <>
      <NewsCard items={dash.announcements} />
      <div className="ca-grid ca-grid-4">
        <StatCard
          label="Course progress"
          value={`${stats.overall_progress_percent}%`}
          caption={stats.enrolled_courses ? `${plural(stats.active_courses, "active course")} · ${stats.completed_courses} completed` : "No courses yet"}
          icon={BookOpen}
        />
        <StatCard
          label="Lessons completed"
          value={stats.completed_lessons}
          caption={`${plural(stats.pending_lessons, "lesson")} to go · ${formatMinutes(stats.learning_minutes)} learned`}
          icon={CheckCircle2}
        />
        <StatCard
          label="Quiz performance"
          value={stats.quiz.average_best_score === null ? "—" : `${stats.quiz.average_best_score}%`}
          caption={stats.quiz.quizzes_attempted ? `${stats.quiz.quizzes_passed} of ${stats.quiz.quizzes_attempted} quizzes passed` : "No quizzes taken yet"}
          icon={HelpCircle}
        />
        <StatCard
          label="Learning streak"
          value={plural(streak.current_days, "day")}
          caption={streak.active_today ? `Active today · best ${streak.longest_days}` : streak.current_days ? "Learn today to keep it going" : `Best streak: ${plural(streak.longest_days, "day")}`}
          icon={Flame}
          bars={lastWeek.some(Boolean) ? lastWeek.map((v) => (v / weekMax) * 100) : []}
        />
      </div>

      <div className="ca-dash-grid">
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Learning activity</CardTitle>
              <CardDescription>Lessons and quiz attempts over the last 14 days.</CardDescription>
            </div>
          </CardHeader>
          <CardContent><ActivityChart days={dash.activity} /></CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Continue learning</CardTitle>
              <CardDescription>Your courses in progress.</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            {dash.courses.length === 0 ? (
              <EmptyState icon={BookOpen} title="No courses yet" action={<Link to="/app/student/courses">Browse the catalogue</Link>} />
            ) : (
              <ul className="ca-dash-courses">
                {dash.courses.map((c) => (
                  <li key={c.id}>
                    <Link className="ca-text-link" to={`/app/student/learn/${c.slug}`}>{c.title}</Link>
                    <ProgressBar value={c.enrollment.progress_percent} label={`${c.title} progress`} size="sm" />
                    <span className="ca-dash-muted">
                      {c.enrollment.completed ? "Completed" : `${c.enrollment.completed_lessons} of ${c.enrollment.total_lessons} lessons`}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="ca-dash-grid">
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Recent activity</CardTitle>
              <CardDescription>Your latest progress.</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            {dash.recent_activity.length === 0 ? (
              <p className="ca-dash-muted">Nothing yet — complete a lesson and it will appear here.</p>
            ) : (
              <ul className="ca-dash-list">
                {dash.recent_activity.map((e, i) => {
                  const Icon = ACTIVITY_ICON[e.type] || CheckCircle2;
                  return (
                    <li key={`${e.type}-${e.at}-${i}`} className="ca-dash-list__item">
                      <Icon size={16} className="ca-dash-list__icon" aria-hidden="true" />
                      <div>
                        <Link className="ca-dash-list__title" to={e.link}>{e.title}</Link>
                        <div className="ca-dash-list__meta">{e.course}</div>
                      </div>
                      <span className="ca-dash-list__time">{timeAgo(e.at)}</span>
                    </li>
                  );
                })}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Notifications</CardTitle>
              <CardDescription>{dash.notifications.unread_count ? `${dash.notifications.unread_count} unread` : "You're all caught up."}</CardDescription>
            </div>
            <Link className="ca-text-link" to="/app/student/notifications">View all</Link>
          </CardHeader>
          <CardContent>
            {dash.notifications.recent.length === 0 ? (
              <p className="ca-dash-muted">No notifications yet.</p>
            ) : (
              <ul className="ca-dash-list">
                {dash.notifications.recent.map((n) => (
                  <li key={n.id} className="ca-dash-list__item">
                    <Bell size={16} className="ca-dash-list__icon" aria-hidden="true" />
                    <div>
                      <div className="ca-dash-list__title">{n.title}{!n.is_read && <Badge variant="blue">New</Badge>}</div>
                      {n.body && <div className="ca-dash-list__meta">{n.body}</div>}
                    </div>
                    <span className="ca-dash-list__time">{timeAgo(n.created_at)}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <AchievementsCard card={dash.achievements} />
      <CtfCard ctf={dash.ctf} />
      <LabsCard labs={dash.labs} />

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Recommended for you</CardTitle>
            <CardDescription>Based on your courses and learning paths.</CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          {dash.recommendations.length === 0 ? (
            <p className="ca-dash-muted">You are enrolled in every published course. New courses will appear here.</p>
          ) : (
            <ul className="ca-dash-recs">
              {dash.recommendations.map((c) => (
                <li key={c.id} className="ca-dash-rec">
                  <div className="ca-catalog__top"><DifficultyBadge value={c.difficulty} /><span className="ca-dash-muted">{c.reason}</span></div>
                  <Link className="ca-text-link ca-dash-rec__title" to={`/app/student/courses/${c.slug}`}>{c.title}</Link>
                  <p className="ca-dash-muted">{c.summary}</p>
                  <span className="ca-dash-muted"><Clock size={13} aria-hidden="true" /> {formatMinutes(c.estimated_minutes)} · {plural(c.lesson_count, "lesson")}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </>
  );
}

function NewsCard({ items }) {
  if (!items?.length) return null;
  return (
    <Card>
      <CardHeader>
        <CardTitle><Megaphone size={16} aria-hidden="true" /> Announcements</CardTitle>
        <Link className="ca-text-link" to="/app/student/announcements">Read all</Link>
      </CardHeader>
      <CardContent>
        <ul className="ca-dash-list">
          {items.map((a) => (
            <li key={a.id} className="ca-dash-list__item">
              <Megaphone size={16} className="ca-dash-list__icon" aria-hidden="true" />
              <div>
                <Link className="ca-dash-list__title" to="/app/student/announcements">{a.title}</Link>
                <div className="ca-dash-list__meta">{a.course ? a.course.title : "CyberArena"}</div>
              </div>
              <span className="ca-dash-list__time">{timeAgo(a.published_at)}</span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

function AchievementsCard({ card }) {
  if (!card) return null;
  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle><Award size={16} aria-hidden="true" /> Level and badges</CardTitle>
          <CardDescription>{card.earned_count} of {card.total} badges earned</CardDescription>
        </div>
        <Link className="ca-text-link" to="/app/student/achievements">All achievements</Link>
      </CardHeader>
      <CardContent>
        <LevelCard level={card.level} />
        {card.recent.length > 0 && (
          <ul className="ca-dash-list">
            {card.recent.map((b) => (
              <li key={b.id} className="ca-dash-list__item">
                <Award size={16} className="ca-dash-list__icon" aria-hidden="true" />
                <div><div className="ca-dash-list__title">{b.title}</div><div className="ca-dash-list__meta">{b.description}</div></div>
                <span className="ca-dash-list__time">{timeAgo(b.earned_at)}</span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function LabsCard({ labs }) {
  if (!labs) return null;
  const open = labs.active_session;
  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle><Boxes size={16} aria-hidden="true" /> Virtual labs</CardTitle>
          <CardDescription>{labs.completed} of {labs.total_labs} completed</CardDescription>
        </div>
        <Link className="ca-text-link" to="/app/student/practice-labs">Open labs <ArrowRight size={14} aria-hidden="true" /></Link>
      </CardHeader>
      <CardContent>
        {open && <Alert variant="info" title="Lab in progress"><Link to={`/app/labs/${open.lab.slug}/workspace`}>{open.lab.title}</Link></Alert>}
        {labs.recent.length === 0 ? (
          !open && <p className="ca-dash-muted">{labs.total_labs ? "You have not finished a lab yet." : "No labs have been published yet."}</p>
        ) : (
          <ul className="ca-dash-list">
            {labs.recent.map((s) => (
              <li key={s.id} className="ca-dash-list__item">
                <Boxes size={16} className="ca-dash-list__icon" aria-hidden="true" />
                <div>
                  <Link className="ca-dash-list__title" to={`/app/labs/${s.lab.slug}/results`}>{s.lab.title}</Link>
                  <div className="ca-dash-list__meta">{s.score_percent == null ? s.status : `${s.status} · ${s.score_percent}%`}</div>
                </div>
                <span className="ca-dash-list__time">{timeAgo(s.ended_at)}</span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function CtfCard({ ctf }) {
  if (!ctf) return null;
  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle><Flag size={16} aria-hidden="true" /> CTF challenges</CardTitle>
          <CardDescription>
            {ctf.solved} of {ctf.total_challenges} solved · {ctf.points} points
            {ctf.rank ? ` · rank #${ctf.rank}` : ""}
          </CardDescription>
        </div>
        <Link className="ca-text-link" to="/app/student/ctf">Open challenges <ArrowRight size={14} aria-hidden="true" /></Link>
      </CardHeader>
      <CardContent>
        {ctf.recent.length === 0 ? (
          <p className="ca-dash-muted">
            {ctf.total_challenges ? "You have not solved a challenge yet. Beginner challenges are a good start." : "No challenges have been published yet."}
          </p>
        ) : (
          <ul className="ca-dash-list">
            {ctf.recent.map((c) => (
              <li key={c.slug} className="ca-dash-list__item">
                <Trophy size={16} className="ca-dash-list__icon" aria-hidden="true" />
                <div>
                  <Link className="ca-dash-list__title" to={`/app/student/ctf/${c.slug}`}>{c.title}</Link>
                  <div className="ca-dash-list__meta">{c.points_awarded ? `+${c.points_awarded} points` : "Solved"}</div>
                </div>
                <span className="ca-dash-list__time">{timeAgo(c.at)}</span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
