/**
 * FILE: src/pages/public/Pricing.jsx
 * PURPOSE: Says that the platform is free and lists what an account includes.
 * There are no paid plans: add one here only when it really exists.
 * USED BY: App.jsx (route "/pricing").
 */
import { Link } from "react-router-dom";
import { Check } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button, Card, CardContent, CardHeader, CardTitle } from "../../components/ui";
import "./Pricing.css";

const GROUPS = [
  { title: "Learn", features: ["All published courses and learning paths", "Quizzes with explanations", "Progress tracking and resume", "Certificates that others can verify"] },
  { title: "Practise", features: ["Virtual labs with a browser terminal", "CTF challenges with hints", "Lab results and feedback", "Reset a lab whenever you like"] },
  { title: "Stay motivated", features: ["Points, levels and badges", "Weekly and all-time leaderboard", "Your own learning analytics", "Privacy settings for your profile"] },
];

export function Pricing() {
  return (
    <div className="ca-container ca-page-stack ca-pricing">
      <PageHeader
        eyebrow="Pricing"
        title="CyberArena is free"
        description="One account, everything included. There are no paid plans and we never ask for a card."
      />
      <div className="ca-pricing__grid">
        {GROUPS.map((group) => (
          <Card key={group.title} className="ca-pricing__card">
            <CardHeader stack><CardTitle className="ca-pricing__name">{group.title}</CardTitle></CardHeader>
            <CardContent>
              <ul className="ca-pricing__features">
                {group.features.map((f) => <li key={f}><Check size={16} className="ca-pricing__check" aria-hidden="true" /> {f}</li>)}
              </ul>
            </CardContent>
          </Card>
        ))}
      </div>
      <p className="ca-pricing__desc">Labs share one computer, so the number of labs running at the same time is limited for everyone.</p>
      <Link to="/register"><Button size="lg">Create free account</Button></Link>
    </div>
  );
}
