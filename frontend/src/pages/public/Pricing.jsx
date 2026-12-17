import { Link } from "react-router-dom";
import { Check } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button } from "../../components/ui";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_PRICING_TIERS } from "../../data/mockPreviewData";
import "./Pricing.css";

export function Pricing() {
  return (
    <div className="ca-container ca-page-stack ca-pricing">
      <PageHeader
        eyebrow="Pricing"
        title="Simple plans for every learner"
        description="Start free and scale as your skills grow. Preview tiers for UI — billing is not implemented yet."
      />

      <div className="ca-pricing__grid">
        {PREVIEW_PRICING_TIERS.map((tier) => (
          <Card key={tier.name} highlighted={tier.highlighted} className="ca-pricing__card">
            <CardHeader stack>
              <CardTitle className="ca-pricing__name">{tier.name}</CardTitle>
              <div className="ca-pricing__price">
                <span className="ca-pricing__amount">{tier.price}</span>
                <span className="ca-pricing__period">{tier.period}</span>
              </div>
              <p className="ca-pricing__desc">{tier.description}</p>
            </CardHeader>
            <CardContent>
              <ul className="ca-pricing__features">
                {tier.features.map((f) => (
                  <li key={f}>
                    <Check size={16} className="ca-pricing__check" /> {f}
                  </li>
                ))}
              </ul>
            </CardContent>
            <CardFooter>
              <Link to="/register" className="ca-pricing__action">
                <Button variant={tier.highlighted ? "primary" : "outline"} fullWidth>
                  {tier.highlighted ? "Start free trial" : "Get started"}
                </Button>
              </Link>
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  );
}