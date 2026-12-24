/**
 * FILE: src/pages/shared/course/CourseForm.jsx
 *
 * PURPOSE:
 *   "Details" of a course: title, texts, category, difficulty, duration,
 *   cover image, and (admin only) the instructor who owns it (Phase 7).
 */
import { useState } from "react";

import { Alert, Button, FormField, Input, Select, Textarea } from "../../../components/ui";
import { DIFFICULTIES } from "../../../services/learningService";
import { manageCourses } from "../../../services/manageService";
import { fieldErrorsFromApi } from "../../../utils/formErrors";

function toForm(course) {
  return {
    title: course?.title || "", summary: course?.summary || "", description: course?.description || "",
    prerequisites: course?.prerequisites || "", difficulty: course?.difficulty || "beginner", category_id: course?.category_id ?? "",
    instructor_id: course?.instructor_id ?? "", estimated_minutes: course?.fixed_minutes || 0, cover_image_url: course?.cover_image_url || "",
  };
}

export function CourseForm({ course, options, isAdmin, locked, onSaved, onDirty }) {
  const [form, setForm] = useState(() => toForm(course));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (field) => (e) => { onDirty(true); setForm((f) => ({ ...f, [field]: e.target.value })); };

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    const body = {
      title: form.title.trim(), summary: form.summary, description: form.description, prerequisites: form.prerequisites,
      difficulty: form.difficulty, category_id: form.category_id === "" ? null : Number(form.category_id),
      estimated_minutes: Number(form.estimated_minutes) || 0, cover_image_url: form.cover_image_url.trim() || null,
    };
    if (isAdmin && form.instructor_id !== (course?.instructor_id ?? "")) body.instructor_id = Number(form.instructor_id);
    try {
      const saved = course ? await manageCourses.update(course.id, body) : await manageCourses.create(body);
      onDirty(false);
      onSaved(saved);
    } catch (err) {
      setErrors({ ...fieldErrorsFromApi(err), _form: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save} className="ca-cm-form" noValidate>
      {errors._form && <Alert variant="error">{errors._form}</Alert>}
      <fieldset disabled={locked || busy} className="ca-cm-fieldset">
        <FormField id="co-title" label="Title" required error={errors.title}>
          <Input id="co-title" value={form.title} onChange={set("title")} maxLength={160} hasError={!!errors.title} />
        </FormField>
        <FormField id="co-summary" label="Summary" hint="One line shown on the course card." error={errors.summary}>
          <Input id="co-summary" value={form.summary} onChange={set("summary")} maxLength={300} />
        </FormField>
        <FormField id="co-description" label="Description" hint="Markdown, shown on the course page." error={errors.description}>
          <Textarea id="co-description" rows={7} value={form.description} onChange={set("description")} />
        </FormField>
        <FormField id="co-prerequisites" label="Prerequisites" error={errors.prerequisites}>
          <Textarea id="co-prerequisites" rows={2} value={form.prerequisites} onChange={set("prerequisites")} />
        </FormField>
        <div className="ca-cm-row">
          <FormField id="co-category" label="Category" error={errors.category_id}>
            <Select id="co-category" value={form.category_id} onChange={set("category_id")}>
              <option value="">No category</option>
              {options.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </Select>
          </FormField>
          <FormField id="co-difficulty" label="Difficulty" error={errors.difficulty}>
            <Select id="co-difficulty" value={form.difficulty} onChange={set("difficulty")}>
              {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
            </Select>
          </FormField>
          <FormField id="co-minutes" label="Duration in minutes" hint="0 adds up the lessons." error={errors.estimated_minutes}>
            <Input id="co-minutes" type="number" min={0} value={form.estimated_minutes} onChange={set("estimated_minutes")} />
          </FormField>
        </div>
        <FormField id="co-cover" label="Cover image address" hint="https://… (optional)" error={errors.cover_image_url}>
          <Input id="co-cover" type="url" value={form.cover_image_url} onChange={set("cover_image_url")} maxLength={500} hasError={!!errors.cover_image_url} />
        </FormField>
        {isAdmin && (
          <FormField id="co-instructor" label="Instructor" hint="The instructor who may edit this course." error={errors.instructor_id}>
            <Select id="co-instructor" value={form.instructor_id} onChange={set("instructor_id")}>
              {!course && <option value="">Me</option>}
              {course && !options.instructors.some((i) => i.id === course.instructor_id) && (
                <option value={course.instructor_id ?? ""}>{course.instructor?.full_name || "Nobody"} (no active staff account)</option>
              )}
              {options.instructors.map((i) => <option key={i.id} value={i.id}>{i.full_name}</option>)}
            </Select>
          </FormField>
        )}
      </fieldset>
      {!locked && <div><Button type="submit" disabled={busy}>{busy ? "Saving…" : course ? "Save details" : "Create course"}</Button></div>}
    </form>
  );
}
