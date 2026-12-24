/**
 * FILE: src/pages/public/Home.jsx
 *
 * PURPOSE:
 *   Start page: what the platform is, how much is published, categories,
 *   newest paths and courses, and reasons to use it.
 *
 * HONESTY RULE:
 *   Every number and card comes from the API (GET /catalog/stats, /categories,
 *   /courses, /learning-paths). A part whose request fails is left out. The
 *   learner stories are invented and must stay labelled as sample content.
 *
 * USED BY: App.jsx (route "/").
 */
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Brain,
  Eye,
  Flag,
  Network,
  Lock,
  ShieldCheck,
  TerminalSquare,
} from "lucide-react";

import { Button } from "../../components/ui";
import { Badge, Card, CardDescription, CardHeader, CardTitle } from "../../components/ui";
import { CourseCard } from "../../components/learning/CourseCard";
import { PathCard } from "../../components/learning/PathCard";
import { catalog } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";
import "./Home.css";

const FEATURES = [
  {
    icon: TerminalSquare,
    title: "Browser-based Linux terminal",
    text: "Practise real commands inside an isolated, resource-limited virtual lab — no local setup required.",
  },
  {
    icon: Network,
    title: "Controlled network labs",
    text: "Explore segmented defensive network topologies in a sandboxed environment built for learning.",
  },
  {
    icon: Flag,
    title: "CTF challenges",
    text: "Test your skills against curated capture-the-flag challenges with points and leaderboards.",
  },
  {
    icon: Brain,
    title: "Guided learning paths",
    text: "Follow structured defensive tracks from SOC fundamentals through network defence and app security.",
  },
];

const STAT_LABELS = [
  ["courses", "Courses"],
  ["learning_paths", "Learning paths"],
  ["labs", "Virtual labs"],
  ["challenges", "CTF challenges"],
];

const REASONS = [
  { icon: Lock, title: "Safe to experiment", text: "Every lab is a private container without internet access. It is removed when you finish." },
  { icon: ShieldCheck, title: "Free, without a catch", text: "All courses, labs and challenges are included. There is no paid plan and no payment form." },
  { icon: Eye, title: "Progress you can see", text: "Points, streaks, quiz results and certificates come from work you actually completed." },
];

const STORIES = [
  { who: "Student, second year", text: "I start with the Linux course, then open the matching lab and try each command myself." },
  { who: "Instructor", text: "I write a course with quizzes, send it for review and later see which questions were hard." },
  { who: "Future SOC analyst", text: "I practise log analysis with challenges and use the hints only when I am stuck." },
];

export function Home() {
  // Real catalogue data (empty until content is published). No mock data here.
  const stats = useAsync(() => catalog.stats(), []);
  const categories = useAsync(() => catalog.categories(), []);
  const paths = useAsync(() => catalog.paths(), []);
  const courses = useAsync(() => catalog.courses({ per_page: 4 }), []);

  return (
    <div className="ca-home">
      {/* Hero */}
      <section className="ca-home__hero">
        <div className="ca-container ca-home__hero-inner">
          <div className="ca-home__hero-copy">
            <Badge variant="blue" dot>
              Cybersecurity learning platform
            </Badge>
            <h1 className="ca-home__hero-title">
              Learn cyber defence by doing, not just watching.
            </h1>
            <p className="ca-home__hero-subtitle">
              CyberArena pairs structured courses with real virtual labs, browser
              terminals and CTF challenges so you build practical network defence
              and security skills in a controlled, safe environment.
            </p>
            <div className="ca-home__hero-actions">
              <Link to="/register">
                <Button size="lg">
                  Get started free <ArrowRight size={18} />
                </Button>
              </Link>
              <Link to="/courses">
                <Button variant="outline" size="lg">
                  Browse courses
                </Button>
              </Link>
            </div>
            <div className="ca-home__hero-trust">
              <span>✓ Isolated labs</span>
              <span>✓ Progress tracking</span>
              <span>✓ Role-based access</span>
            </div>
          </div>

          <div className="ca-home__hero-art" aria-hidden="true">
            <div className="ca-home__art-card">
              <div className="ca-home__art-header">
                <span className="ca-home__art-dot" />
                <span className="ca-home__art-dot" />
                <span className="ca-home__art-dot" />
              </div>
              <div className="ca-home__art-body">
                <span className="ca-home__art-prompt">$</span>
                <span className="ca-home__art-command">grep "Failed" auth.log</span>
                <div className="ca-home__art-output">
                  <div>Failed password for root</div>
                  <div>Failed password for admin</div>
                  <div>Failed password for root</div>
                </div>
              </div>
            </div>
            <div className="ca-home__art-badge">
              <ShieldCheck size={16} /> Lab sandboxed
            </div>
          </div>
        </div>
      </section>
      {/* Stats */}
      {stats.data && (
        <section className="ca-home__stats" aria-label="Published content">
          <div className="ca-container ca-home__stats-grid">
            {STAT_LABELS.map(([key, label]) => (
              <div key={key} className="ca-home__stat">
                <div className="ca-home__stat-value">{stats.data[key]}</div>
                <div className="ca-home__stat-label">{label}</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Features */}
      <section className="ca-home__section ca-container">
        <div className="ca-home__section-head">
          <div>
            <div className="ca-home__eyebrow">What you can do</div>
            <h2 className="ca-home__section-title">A complete practice environment</h2>
            <p className="ca-home__section-sub">
              Everything you need to move from concepts to real, hands-on security skills.
            </p>
          </div>
        </div>
        <div className="ca-grid ca-grid-4">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <Card key={f.title} interactive>
                <CardHeader stack flushBottom>
                  <span className="ca-home__feature-icon">
                    <Icon size={22} />
                  </span>
                  <CardTitle>{f.title}</CardTitle>
                  <CardDescription>{f.text}</CardDescription>
                </CardHeader>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Categories */}
      {categories.data?.length > 0 && (
        <section className="ca-container" aria-labelledby="home-categories">
          <h2 id="home-categories" className="ca-home__section-title">Explore by category</h2>
          <ul className="ca-home__categories">
            {categories.data.map((c) => (
              <li key={c.slug}><Link to={`/courses?category=${encodeURIComponent(c.slug)}`}>{c.name}</Link></li>
            ))}
          </ul>
        </section>
      )}

      {/* Learning paths preview */}
      {paths.data?.length > 0 && (
        <section className="ca-home__section ca-home__section--subtle">
          <div className="ca-container">
            <div className="ca-home__section-head">
              <div>
                <div className="ca-home__eyebrow">Learning paths</div>
                <h2 className="ca-home__section-title">Start with a clear direction</h2>
              </div>
              <Link to="/learning-paths">
                <Button variant="ghost">
                  View all paths <ArrowRight size={16} />
                </Button>
              </Link>
            </div>
            <div className="ca-grid ca-grid-3">
              {paths.data.slice(0, 3).map((p) => (
                <PathCard key={p.id} path={p} />
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Courses preview */}
      {courses.data?.items.length > 0 && (
        <section className="ca-home__section ca-container">
          <div className="ca-home__section-head">
            <div>
              <div className="ca-home__eyebrow">Courses</div>
              <h2 className="ca-home__section-title">Latest courses</h2>
            </div>
            <Link to="/courses">
              <Button variant="ghost">
                Browse all courses <ArrowRight size={16} />
              </Button>
            </Link>
          </div>
          <div className="ca-grid ca-grid-4">
            {courses.data.items.map((c) => (
              <CourseCard key={c.id} course={c} />
            ))}
          </div>
        </section>
      )}

      {/* Why CyberArena */}
      <section className="ca-home__section ca-home__section--subtle">
        <div className="ca-container">
          <div className="ca-home__section-head"><h2 className="ca-home__section-title">Why choose CyberArena</h2></div>
          <div className="ca-grid ca-grid-3">
            {REASONS.map(({ icon: Icon, title, text }) => (
              <Card key={title}>
                <CardHeader stack flushBottom>
                  <span className="ca-home__feature-icon"><Icon size={22} /></span>
                  <CardTitle>{title}</CardTitle>
                  <CardDescription>{text}</CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Sample stories */}
      <section className="ca-home__section ca-container">
        <div className="ca-home__section-head">
          <div>
            <h2 className="ca-home__section-title">How people could use it</h2>
            <p className="ca-home__section-sub">Sample content: invented examples, not reviews by real users.</p>
          </div>
        </div>
        <div className="ca-grid ca-grid-3">
          {STORIES.map((s) => (
            <Card key={s.who}>
              <CardHeader stack flushBottom>
                <Badge>Sample</Badge>
                <CardDescription>{s.text}</CardDescription>
                <strong>{s.who}</strong>
              </CardHeader>
            </Card>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="ca-home__cta ca-container">
        <div className="ca-home__cta-card">
          <div>
            <h2 className="ca-home__cta-title">Ready to start your defence journey?</h2>
            <p className="ca-home__cta-sub">
              Create a free account, pick a path, and launch your first lab today.
            </p>
          </div>
          <Link to="/register">
            <Button variant="secondary" size="lg">
              Create free account <ArrowRight size={18} />
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}