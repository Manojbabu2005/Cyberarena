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

      <div className="ca-about__cta">
        <div>
          <h2 className="ca-about__cta-title">Learn about our learning paths</h2>
          <p className="ca-about__cta-sub">Explore the guided tracks designed to take you from beginner to specialist.</p>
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