/**
 * FILE: src/pages/admin/CategoryAdmin.jsx
 * PURPOSE: Add, rename and delete course categories (Phase 7). A category that
 * a course or learning path still uses cannot be deleted (server rule).
 */
import { useState } from "react";

import { Alert, Button, Card, CardContent, Input, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { manageCourses, managePaths } from "../../services/manageService";
import { firstMessage } from "../../utils/formErrors";
import { ConfirmButton } from "../shared/course/ConfirmButton";

function CategoryRow({ category, run }) {
  const [name, setName] = useState(category.name);
  const changed = name.trim() && name.trim() !== category.name;
  return (
    <li>
      <form className="ca-co-add ca-co-module__name" onSubmit={(e) => { e.preventDefault(); if (changed) run(() => managePaths.renameCategory(category.id, name.trim())); }}>
        <Input aria-label={`Name of category ${category.name}`} value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
        {changed && <Button type="submit" size="sm">Rename</Button>}
      </form>
      <ConfirmButton label={`Delete category ${category.name}`} onConfirm={() => run(() => managePaths.removeCategory(category.id))} />
    </li>
  );
}

export function CategoryAdmin() {
  const { data, error, reload } = useAsync(() => manageCourses.options(), []);
  const [problem, setProblem] = useState("");
  const [name, setName] = useState("");
  const run = async (fn) => {
    setProblem("");
    try {
      await fn();
      await reload();
      return true;
    } catch (err) {
      setProblem(firstMessage(err.details) || err.message);
      return false;
    }
  };
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading categories…" />;
  return (
    <Card>
      <CardContent>
        {problem && <Alert variant="error">{problem}</Alert>}
        <ul className="ca-co-lessons">{data.categories.map((c) => <CategoryRow key={`${c.id}-${c.name}`} category={c} run={run} />)}</ul>
        <form className="ca-co-add" onSubmit={async (e) => { e.preventDefault(); if (await run(() => managePaths.createCategory(name.trim()))) setName(""); }}>
          <Input aria-label="New category" placeholder="New category" value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
          <Button type="submit" size="sm" variant="outline" disabled={name.trim().length < 2}>Add category</Button>
        </form>
      </CardContent>
    </Card>
  );
}
