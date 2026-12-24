/**
 * FILE: src/pages/shared/course/QuizBuilder.jsx
 *
 * PURPOSE:
 *   Create or replace the quiz of a lesson (Phase 7). A lesson with a quiz is
 *   completed by passing it.
 *
 * RULES (checked by the server, services/authoring_service._validate_quiz):
 *   one correct option for "single" and "true or false", at least one for
 *   "multiple"; a quiz that learners have already taken cannot be replaced.
 */
import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";

import { Alert, Button, Card, CardContent, CardHeader, CardTitle, FormField, Input, Select, Textarea } from "../../../components/ui";
import { manageCourses } from "../../../services/manageService";
import { firstMessage } from "../../../utils/formErrors";
import { ConfirmButton } from "./ConfirmButton";
import { changeType, formToQuiz, newOption, newQuestion, QUESTION_TYPES, quizToForm } from "./structure";

function Question({ question: q, number, error, onChange, onRemove }) {
  const patch = (values) => onChange({ ...q, ...values });
  const setOption = (key, values) => patch({ options: q.options.map((o) => (o.key === key ? { ...o, ...values } : o)) });
  const mark = (key, checked) => (q.question_type === "multiple"
    ? setOption(key, { is_correct: checked })
    : patch({ options: q.options.map((o) => ({ ...o, is_correct: o.key === key })) }));
  const fixed = q.question_type === "true_false";
  const id = `quiz-q${q.key}`;
  return (
    <fieldset className="ca-lm-task">
      <legend>Question {number}</legend>
      {error && <Alert variant="error">{error}</Alert>}
      <FormField id={`${id}-prompt`} label="Question">
        <Textarea id={`${id}-prompt`} rows={2} value={q.prompt} maxLength={2000} onChange={(e) => patch({ prompt: e.target.value })} />
      </FormField>
      <div className="ca-co-two">
        <FormField id={`${id}-type`} label="Type">
          <Select id={`${id}-type`} value={q.question_type} onChange={(e) => onChange(changeType(q, e.target.value))}>
            {Object.entries(QUESTION_TYPES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </Select>
        </FormField>
        <FormField id={`${id}-points`} label="Points">
          <Input id={`${id}-points`} type="number" min={1} max={100} value={q.points} onChange={(e) => patch({ points: e.target.value })} />
        </FormField>
      </div>
      <div className="ca-co-options">
        <span className="ca-field__label">Options (mark what is correct)</span>
        {q.options.map((o, i) => (
          <div key={o.key} className="ca-co-option">
            <input type={q.question_type === "multiple" ? "checkbox" : "radio"} name={`${id}-correct`} checked={o.is_correct}
              aria-label={`Option ${i + 1} of question ${number} is correct`} onChange={(e) => mark(o.key, e.target.checked)} />
            <Input aria-label={`Option ${i + 1} of question ${number}`} value={o.text} maxLength={500} onChange={(e) => setOption(o.key, { text: e.target.value })} />
            {!fixed && q.options.length > 2 && (
              <Button size="sm" variant="ghost" aria-label={`Remove option ${i + 1} of question ${number}`}
                onClick={() => patch({ options: q.options.filter((x) => x.key !== o.key) })}><Trash2 size={14} aria-hidden="true" /></Button>
            )}
          </div>
        ))}
        {!fixed && q.options.length < 8 && (
          <div><Button size="sm" variant="ghost" onClick={() => patch({ options: [...q.options, newOption()] })}><Plus size={14} aria-hidden="true" /> Add option</Button></div>
        )}
      </div>
      <FormField id={`${id}-explanation`} label="Explanation" hint="Shown after the learner has answered.">
        <Input id={`${id}-explanation`} value={q.explanation} maxLength={2000} onChange={(e) => patch({ explanation: e.target.value })} />
      </FormField>
      {onRemove && <div><Button size="sm" variant="ghost" onClick={onRemove}><Trash2 size={14} aria-hidden="true" /> Remove question {number}</Button></div>}
    </fieldset>
  );
}

export function QuizBuilder({ lesson, locked, onReload, onDirty }) {
  const [form, setForm] = useState(() => (lesson.quiz ? quizToForm(lesson.quiz) : null));
  const [error, setError] = useState(null);
  const [state, setState] = useState("idle");
  const change = (next) => { onDirty(true); setState("idle"); setForm(next); };
  const set = (field) => (e) => change({ ...form, [field]: e.target.value });

  const run = async (fn, done) => {
    setState("saving");
    setError(null);
    try {
      await fn();
      onDirty(false);
      setState(done);
      await onReload();
    } catch (err) {
      setError(err);
      setState("idle");
    }
  };
  const problems = error?.details?.questions || {};
  const general = error && (firstMessage(error.details?.title || error.details?.pass_percentage || error.details?.max_attempts) || error.message);

  return (
    <Card>
      <CardHeader><CardTitle>Quiz</CardTitle></CardHeader>
      <CardContent>
        {!form && (
          <>
            <p className="ca-cm-muted">No quiz. Learners finish this lesson with “Mark complete”.</p>
            {!locked && <Button variant="outline" size="sm" onClick={() => change(quizToForm(null))}><Plus size={14} aria-hidden="true" /> Add a quiz</Button>}
          </>
        )}
        {form && (
          <form className="ca-cm-form" noValidate onSubmit={(e) => { e.preventDefault(); run(() => manageCourses.saveQuiz(lesson.id, formToQuiz(form)), "saved"); }}>
            {general && <Alert variant="error">{general}</Alert>}
            <fieldset disabled={locked || state === "saving"} className="ca-cm-fieldset">
              <div className="ca-cm-row">
                <FormField id="qz-title" label="Quiz title"><Input id="qz-title" value={form.title} maxLength={160} onChange={set("title")} /></FormField>
                <FormField id="qz-pass" label="Pass mark in %"><Input id="qz-pass" type="number" min={1} max={100} value={form.pass_percentage} onChange={set("pass_percentage")} /></FormField>
                <FormField id="qz-attempts" label="Attempts allowed" hint="Empty = unlimited">
                  <Input id="qz-attempts" type="number" min={1} max={100} value={form.max_attempts} onChange={set("max_attempts")} />
                </FormField>
              </div>
              {form.questions.map((q, i) => (
                <Question key={q.key} question={q} number={i + 1} error={firstMessage(problems[i])}
                  onChange={(next) => change({ ...form, questions: form.questions.map((x) => (x.key === q.key ? next : x)) })}
                  onRemove={form.questions.length > 1 ? () => change({ ...form, questions: form.questions.filter((x) => x.key !== q.key) }) : null} />
              ))}
              {!locked && (
                <div className="ca-co-lesson-bar">
                  <Button type="submit">{state === "saving" ? "Saving…" : "Save quiz"}</Button>
                  <Button variant="outline" onClick={() => change({ ...form, questions: [...form.questions, newQuestion()] })}><Plus size={14} aria-hidden="true" /> Add question</Button>
                  {lesson.quiz
                    ? <ConfirmButton label="Delete quiz" onConfirm={() => run(async () => { await manageCourses.removeQuiz(lesson.id); setForm(null); }, "idle")}>Delete quiz</ConfirmButton>
                    : <Button variant="ghost" onClick={() => { setForm(null); setError(null); onDirty(false); }}>Cancel</Button>}
                  <span role="status" className="ca-cm-muted">{state === "saved" ? "Quiz saved." : ""}</span>
                </div>
              )}
            </fieldset>
          </form>
        )}
      </CardContent>
    </Card>
  );
}
