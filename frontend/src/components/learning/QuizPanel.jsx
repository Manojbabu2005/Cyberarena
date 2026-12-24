/**
 * FILE: src/components/learning/QuizPanel.jsx
 *
 * PURPOSE:
 *   Lets a learner take a lesson's quiz and see graded feedback.
 *
 * DATA FLOW:
 *   GET /learning/quizzes/:id         questions (no answers) + attempt summary
 *   learner selects options           local state {questionId: [optionIds]}
 *   POST /learning/quizzes/:id/attempts -> score, per-question correctness,
 *                                        explanations; correct options only
 *                                        if passed or out of attempts
 *   onPassed()                        tells the workspace to refresh progress
 *
 * NOTE:
 *   The browser never knows the answers before submitting — grading happens
 *   only on the server, so reading this code or the network tab reveals nothing.
 */
import { useState } from "react";

import { Alert, Badge, Button, Card, CardContent, Spinner } from "../ui";
import { learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "./Catalog.css";

const HINTS = { single: "Choose one answer.", true_false: "True or false?", multiple: "Choose all that apply." };

export function QuizPanel({ quizId, onPassed, preview = false }) {
  const { data: quiz, error, loading, reload } = useAsync(() => learning.quiz(quizId), [quizId]);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  if (loading && !quiz) return <Spinner label="Loading quiz…" />;
  if (error) return <Alert variant="error" title="Could not load the quiz">{error.message}</Alert>;

  const summary = result?.summary || quiz.summary;
  const outOfAttempts = summary.attempts_remaining === 0;
  const resultsById = Object.fromEntries((result?.results || []).map((r) => [r.question_id, r]));

  const choose = (question, optionId) => {
    setAnswers((current) => {
      const selected = current[question.id] || [];
      if (question.question_type !== "multiple") return { ...current, [question.id]: [optionId] };
      return {
        ...current,
        [question.id]: selected.includes(optionId) ? selected.filter((id) => id !== optionId) : [...selected, optionId],
      };
    });
  };

  const submit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError("");
    try {
      const response = await learning.submitQuiz(quizId, answers);
      setResult(response);
      if (response.lesson_completed) onPassed?.();
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const retry = () => {
    setResult(null);
    setAnswers({});
    reload();
  };

  const answeredAll = quiz.questions.every((q) => (answers[q.id] || []).length > 0);
  const locked = Boolean(result) || preview;

  return (
    <Card>
      <CardContent>
        <form className="ca-quiz" onSubmit={submit}>
          <div className="ca-quiz__head">
            <h2>{quiz.title}</h2>
            <span className="ca-catalog__meta">
              Pass mark {quiz.pass_percentage}% ·{" "}
              {summary.attempts_remaining === null ? "unlimited attempts" : `${summary.attempts_remaining} attempts left`}
              {summary.passed && <Badge variant="success">Passed</Badge>}
            </span>
          </div>

          {preview && <Alert variant="info">Preview mode: enrol to take this quiz.</Alert>}

          {quiz.questions.map((question, index) => {
            const feedback = resultsById[question.id];
            const selected = answers[question.id] || [];
            const type = question.question_type === "multiple" ? "checkbox" : "radio";
            return (
              <fieldset key={question.id} className="ca-quiz__question">
                <legend>{index + 1}. {question.prompt}</legend>
                <p className="ca-quiz__hint">{HINTS[question.question_type]}</p>
                {question.options.map((option) => {
                  const correctIds = feedback?.correct_option_ids;
                  let state = "";
                  if (correctIds) {
                    if (correctIds.includes(option.id)) state = " ca-quiz__option--correct";
                    else if (selected.includes(option.id)) state = " ca-quiz__option--wrong";
                  }
                  return (
                    <label key={option.id} className={`ca-quiz__option${state}`}>
                      <input
                        type={type}
                        name={`q-${question.id}`}
                        checked={selected.includes(option.id)}
                        onChange={() => choose(question, option.id)}
                        disabled={locked}
                      />
                      {option.text}
                    </label>
                  );
                })}
                {feedback && (
                  <div className={`ca-quiz__feedback ${feedback.correct ? "ca-quiz__feedback--ok" : "ca-quiz__feedback--bad"}`} role="status">
                    <strong>{feedback.correct ? "Correct." : "Not quite."}</strong> {feedback.explanation}
                  </div>
                )}
              </fieldset>
            );
          })}

          {submitError && <Alert variant="error">{submitError}</Alert>}
          {result && (
            <Alert variant={result.attempt.passed ? "success" : "warning"} title={result.attempt.passed ? "Quiz passed" : "Not passed yet"}>
              You scored {result.attempt.score}/{result.attempt.max_score} ({result.attempt.percentage}%).
              {result.attempt.passed ? " This lesson is now complete." : " Review the lesson and try again."}
              {!result.answers_revealed && !result.attempt.passed && " Correct answers are shown once you pass or run out of attempts."}
            </Alert>
          )}

          <div className="ca-quiz__actions">
            {!result && !preview && (
              <Button type="submit" disabled={submitting || !answeredAll || outOfAttempts}>
                {submitting ? "Submitting…" : "Submit answers"}
              </Button>
            )}
            {result && !result.attempt.passed && !outOfAttempts && (
              <Button type="button" variant="outline" onClick={retry}>Try again</Button>
            )}
            {!result && outOfAttempts && <span className="ca-quiz__hint">No attempts left.</span>}
            {!result && !answeredAll && !preview && !outOfAttempts && <span className="ca-quiz__hint">Answer every question to submit.</span>}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
