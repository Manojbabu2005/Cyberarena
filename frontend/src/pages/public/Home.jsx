import { Link } from "react-router-dom";
import {
  ArrowRight,
  Brain,
  Flag,
  Network,
  ShieldCheck,
  TerminalSquare,
  Users,
} from "lucide-react";

import { Button } from "../../components/ui";
import { Badge, Card, CardDescription, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_LEARNING_PATHS, PREVIEW_COURSES } from "../../data/mockPreviewData";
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

const STATS = [
  { value: "120+", label: "Hands-on labs" },
  { value: "15+", label: "Guided paths" },
  { value: "30+", label: "Courses" },
  { value: "1K+", label: "Community learners" },
];

export function Home() {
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
                <span className="ca-home__art-command">nmap -sV 10.10.0.24</span>
                <div className="ca-home__art-output">
                  <div>PORT   STATE SERVICE VERSION</div>
                  <div>22/tcp open  ssh     OpenSSH 9.2</div>
                  <div>80/tcp open  http    nginx 1.24</div>
                  <div>443/tcp open ssl/http Apache</div>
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
      <section className="ca-home__stats">
        <div className="ca-container ca-home__stats-grid">
          {STATS.map((s) => (
            <div key={s.label} className="ca-home__stat">
              <div className="ca-home__stat-value">{s.value}</div>
              <div className="ca-home__stat-label">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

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

      {/* Learning paths preview */}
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
            {PREVIEW_LEARNING_PATHS.map((p) => (
              <Card key={p.id} interactive>
                <CardHeader stack flushBottom>
                  <div className="ca-home__card-top">
                    <Badge variant="neutral">{p.level}</Badge>
                    <span className="ca-home__meta">{p.modulesCount} modules · {p.hours}h</span>
                  </div>
                  <CardTitle>{p.title}</CardTitle>
                  <CardDescription>{p.summary}</CardDescription>
                </CardHeader>
                <CardFooter>
                  <div className="ca-home__tags">
                    {p.tags.map((t) => (
                      <Badge key={t} variant="blue">
                        {t}
                      </Badge>
                    ))}
                  </div>
                </CardFooter>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Courses preview */}
      <section className="ca-home__section ca-container">
        <div className="ca-home__section-head">
          <div>
            <div className="ca-home__eyebrow">Courses</div>
            <h2 className="ca-home__section-title">Popular courses</h2>
          </div>
          <Link to="/courses">
            <Button variant="ghost">
              Browse all courses <ArrowRight size={16} />
            </Button>
          </Link>
        </div>
        <div className="ca-grid ca-grid-4">
          {PREVIEW_COURSES.slice(0, 4).map((c) => (
            <Card key={c.id} interactive>
              <CardHeader stack flushBottom>
                <div className="ca-home__card-top">
                  <Badge variant="neutral">{c.level}</Badge>
                  <span className="ca-home__meta">{c.lessons} lessons · {c.labs} labs</span>
                </div>
                <CardTitle>{c.title}</CardTitle>
                <CardDescription>{c.path}</CardDescription>
              </CardHeader>
              <CardFooter>
                <span className="ca-home__instructor">
                  <Users size={14} /> {c.instructor}
                </span>
              </CardFooter>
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