/**
 * FILE: src/pages/public/About.jsx
 * PURPOSE: Static page: mission, vision, learning philosophy, objectives and
 * methodology. Describe only what the platform really does.
 * USED BY: App.jsx (route "/about").
 */
import { Link } from "react-router-dom";
import { ArrowRight, ShieldCheck, Target, Users } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button } from "../../components/ui";
import { Card, CardDescription, CardHeader, CardTitle } from "../../components/ui";
import "./About.css";

const VALUES = [
  {
    icon: ShieldCheck,
    title: "Safety first",
    text: "Every lab is isolated and resource-limited. We never build unrestricted public hacking environments.",
  },
  {
    icon: Target,
    title: "Practice driven",
    text: "Concepts stick when you apply them. Hands-on terminals, labs and challenges are at the core of every track.",
  },
  {
    icon: Users,
    title: "Built for educators",
    text: "Instructors and admins get the tools to author content and understand how cohorts are learning.",
  },
];

const OBJECTIVES = [
  "Understand how Linux, networks and web applications work before defending them.",
  "Read logs and evidence, and explain what happened.",
  "Practise in a lab until a task works without the hints.",
  "Know the law: test only systems you are allowed to test.",
];

const METHOD = [
  ["Learn", "Short lessons explain one idea at a time, with examples."],
  ["Check", "A quiz shows what you understood and explains the answers afterwards."],
  ["Practise", "A virtual lab or challenge asks you to use the idea yourself."],
  ["Review", "Your progress, results and points show what to repeat."],
];

export function About() {
  return (
    <div className="ca-container ca-page-stack ca-about">
      <PageHeader
        eyebrow="About"
        title="Building confident defenders, safely"
        description="CyberArena is a cybersecurity education platform focused on practical, controlled, hands-on learning."
      />

      <div className="ca-about__intro">
        <h2 className="ca-about__h2">Our mission</h2>
        <p className="ca-about__lead">
          Security skills are best learned through practice in a safe environment. CyberArena
          brings together structured courses, guided learning paths, isolated virtual labs and
          CTF challenges so that students can experiment, make mistakes and improve — without
          ever risking a real system.
        </p>
      </div>

      <div className="ca-grid ca-grid-3">
        {VALUES.map((v) => {
          const Icon = v.icon;
          return (
            <Card key={v.title}>
              <CardHeader stack flushBottom>
                <span className="ca-about__icon">
                  <Icon size={22} />
                </span>
                <CardTitle>{v.title}</CardTitle>
                <CardDescription>{v.text}</CardDescription>
              </CardHeader>
            </Card>
          );
        })}
      </div>

      <div className="ca-grid ca-grid-2">
        <section>
          <h2 className="ca-about__h2">Our vision</h2>
          <p className="ca-about__text">Anyone with a browser can learn to defend computer systems, without expensive equipment and without putting others at risk.</p>
        </section>
        <section>
          <h2 className="ca-about__h2">Learning philosophy</h2>
          <p className="ca-about__text">You learn security by doing. Mistakes are part of it, so a lab can be reset at any time, and a wrong answer costs nothing but another try.</p>
        </section>
        <section>
          <h2 className="ca-about__h2">Learning objectives</h2>
          <ul className="ca-about__text">{OBJECTIVES.map((o) => <li key={o}>{o}</li>)}</ul>
        </section>
        <section>
          <h2 className="ca-about__h2">How we teach</h2>
          <ol className="ca-about__text">{METHOD.map(([step, text]) => <li key={step}><strong>{step}.</strong> {text}</li>)}</ol>
        </section>
      </div>

      <div className="ca-about__cta">
        <div>
          <h2 className="ca-about__cta-title">Learn about our learning paths</h2>
          <p className="ca-about__cta-sub">Explore the guided tracks designed to take you step by step from the basics.</p>
        </div>
        <Link to="/learning-paths">
          <Button size="lg">
            View learning paths <ArrowRight size={18} />
          </Button>
        </Link>
      </div>
    </div>
  );
}