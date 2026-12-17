import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, Clock, Layers } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button } from "../../components/ui";
import { Badge, Card, CardDescription, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_LEARNING_PATHS } from "../../data/mockPreviewData";
import "./Catalog.css";

export function LearningPaths() {
  return (
    <div className="ca-container ca-page-stack ca-catalog">
      <PageHeader
        eyebrow="Learning paths"
        title="Structured defensive learning paths"
        description="Sequenced tracks that take you from fundamentals to specialised security skills. Preview data for UI — live curriculum arrives with the courses module."
      />

      <div className="ca-catalog__grid">
        {PREVIEW_LEARNING_PATHS.map((p) => (
          <Card key={p.id} interactive highlighted={p.level === "Beginner"}>
            <CardHeader stack flushBottom>
              <div className="ca-catalog__top">
                <Badge variant={p.level === "Beginner" ? "success" : "warning"}>{p.level}</Badge>
                <div className="ca-catalog__meta">
                  <span className="ca-catalog__meta-item">
                    <Layers size={14} /> {p.modulesCount} modules
                  </span>
                  <span className="ca-catalog__meta-item">
                    <Clock size={14} /> {p.hours}h
                  </span>
                </div>
              </div>
              <CardTitle>{p.title}</CardTitle>
              <CardDescription>{p.summary}</CardDescription>
            </CardHeader>
            <CardFooter>
              <div className="ca-catalog__footer">
                <div className="ca-catalog__tags">
                  {p.tags.map((t) => (
                    <Badge key={t} variant="blue">
                      {t}
                    </Badge>
                  ))}
                </div>
                <Link to="/register">
                  <Button size="sm">
                    Enroll <ArrowRight size={15} />
                  </Button>
                </Link>
              </div>
            </CardFooter>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader flushBottom>
          <div className="ca-catalog__info">
            <BookOpen size={22} />
            <div>
              <CardTitle>More paths are on the way</CardTitle>
              <CardDescription>
                The full path catalog, progress tracking and prerequisites will be enabled
                in the Learning Paths module.
              </CardDescription>
            </div>
          </div>
        </CardHeader>
      </Card>
    </div>
  );
}