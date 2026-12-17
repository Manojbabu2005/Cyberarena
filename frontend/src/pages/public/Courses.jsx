import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button } from "../../components/ui";
import { Badge, Card, CardDescription, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_COURSES } from "../../data/mockPreviewData";
import "./Catalog.css";

export function Courses() {
  return (
    <div className="ca-container ca-page-stack ca-catalog">
      <PageHeader
        eyebrow="Courses"
        title="Course catalog"
        description="Browse introductory security and networking courses. Preview data for UI — live course content arrives with the courses module."
      />

      <div className="ca-catalog__grid">
        {PREVIEW_COURSES.map((c) => (
          <Card key={c.id} interactive>
            <CardHeader stack flushBottom>
              <div className="ca-catalog__top">
                <Badge variant={c.level === "Beginner" ? "success" : "warning"}>{c.level}</Badge>
                <span className="ca-catalog__meta">
                  {c.lessons} lessons · {c.labs} labs
                </span>
              </div>
              <CardTitle>{c.title}</CardTitle>
              <CardDescription>Path: {c.path}</CardDescription>
            </CardHeader>
            <CardFooter>
              <div className="ca-catalog__footer">
                <span className="ca-catalog__instructor">{c.instructor}</span>
                <Link to="/register">
                  <Button size="sm">
                    View course <ArrowRight size={15} />
                  </Button>
                </Link>
              </div>
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  );
}