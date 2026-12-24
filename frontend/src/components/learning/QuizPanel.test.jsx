/**
 * FILE: src/components/learning/QuizPanel.test.jsx
 * PURPOSE: Tests taking a quiz: answering, submitting, and seeing the result.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/learningService", () => ({ learning: { quiz: vi.fn(), submitQuiz: vi.fn() } }));

import { learning } from "../../services/learningService";
import { QuizPanel } from "./QuizPanel";
import { renderWithProviders } from "../../test/utils";

const QUIZ = {
  id: 7,
  title: "Filesystem check",
  pass_percentage: 70,
  max_attempts: null,
  summary: { attempt_count: 0, attempts_remaining: null, best_percentage: null, passed: false },
  questions: [
    { id: 1, prompt: "Which command prints the working directory?", question_type: "single", points: 1,
      options: [{ id: 11, text: "pwd" }, { id: 12, text: "ls" }] },
    { id: 2, prompt: "Pick the log locations", question_type: "multiple", points: 1,
      options: [{ id: 21, text: "/var/log" }, { id: 22, text: "/etc" }, { id: 23, text: "/usr/share/doc" }] },
  ],
};

describe("QuizPanel", () => {
  beforeEach(() => vi.clearAllMocks());

  it("renders questions without any answer data and requires every question", async () => {
    learning.quiz.mockResolvedValue(QUIZ);
    renderWithProviders(<QuizPanel quizId={7} />);
    expect(await screen.findByText("Filesystem check")).toBeInTheDocument();
    expect(screen.getAllByRole("radio")).toHaveLength(2);
    expect(screen.getAllByRole("checkbox")).toHaveLength(3);
    expect(screen.getByRole("button", { name: /submit answers/i })).toBeDisabled();
  });

  it("submits selected options as {questionId: [optionIds]} and shows feedback", async () => {
    learning.quiz.mockResolvedValue(QUIZ);
    learning.submitQuiz.mockResolvedValue({
      attempt: { id: 1, score: 1, max_score: 2, percentage: 50, passed: false },
      results: [
        { question_id: 1, correct: true, explanation: "pwd = print working directory", selected_option_ids: [11], correct_option_ids: null },
        { question_id: 2, correct: false, explanation: "Both /var/log and /etc", selected_option_ids: [21], correct_option_ids: null },
      ],
      summary: { attempt_count: 1, attempts_remaining: null, best_percentage: 50, passed: false },
      answers_revealed: false,
      lesson_completed: false,
    });
    const onPassed = vi.fn();
    renderWithProviders(<QuizPanel quizId={7} onPassed={onPassed} />);
    const user = userEvent.setup();
    await user.click(await screen.findByLabelText("pwd"));
    await user.click(screen.getByLabelText("/var/log"));
    await user.click(screen.getByRole("button", { name: /submit answers/i }));
    await waitFor(() => expect(learning.submitQuiz).toHaveBeenCalledWith(7, { 1: [11], 2: [21] }));
    expect(await screen.findByText(/You scored 1\/2/)).toBeInTheDocument();
    expect(screen.getByText(/pwd = print working directory/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /try again/i })).toBeInTheDocument();
    expect(onPassed).not.toHaveBeenCalled();
  });

  it("calls onPassed when the attempt completes the lesson", async () => {
    learning.quiz.mockResolvedValue(QUIZ);
    learning.submitQuiz.mockResolvedValue({
      attempt: { id: 2, score: 2, max_score: 2, percentage: 100, passed: true },
      results: [
        { question_id: 1, correct: true, explanation: "", selected_option_ids: [11], correct_option_ids: [11] },
        { question_id: 2, correct: true, explanation: "", selected_option_ids: [21, 22], correct_option_ids: [21, 22] },
      ],
      summary: { attempt_count: 1, attempts_remaining: null, best_percentage: 100, passed: true },
      answers_revealed: true,
      lesson_completed: true,
    });
    const onPassed = vi.fn();
    renderWithProviders(<QuizPanel quizId={7} onPassed={onPassed} />);
    const user = userEvent.setup();
    await user.click(await screen.findByLabelText("pwd"));
    await user.click(screen.getByLabelText("/var/log"));
    await user.click(screen.getByLabelText("/etc"));
    await user.click(screen.getByRole("button", { name: /submit answers/i }));
    expect(await screen.findByText("Quiz passed")).toBeInTheDocument();
    expect(onPassed).toHaveBeenCalledTimes(1);
  });

  it("does not allow submissions in preview mode", async () => {
    learning.quiz.mockResolvedValue(QUIZ);
    renderWithProviders(<QuizPanel quizId={7} preview />);
    expect(await screen.findByText(/Preview mode/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /submit answers/i })).not.toBeInTheDocument();
  });
});
