/**
 * FILE: src/pages/shared/course/structure.test.js
 * PURPOSE: Tests for the functions that reorder modules and lessons.
 */
import { describe, expect, it } from "vitest";
import { changeType, formToQuiz, moveLesson, moveModule, quizToForm } from "./structure";

const S = [{ id: 1, lesson_ids: [10, 11] }, { id: 2, lesson_ids: [] }, { id: 3, lesson_ids: [30] }];
const ids = (s) => s && s.map((m) => m.lesson_ids);

describe("course order", () => {
  it("moves modules and stops at the ends", () => {
    expect(moveModule(S, 2, -1).map((m) => m.id)).toEqual([2, 1, 3]);
    expect(moveModule(S, 1, -1)).toBeNull();
    expect(moveModule(S, 3, 1)).toBeNull();
  });

  it("moves lessons inside a module and across its edge", () => {
    expect(ids(moveLesson(S, 10, 1))).toEqual([[11, 10], [], [30]]);
    expect(ids(moveLesson(S, 11, 1))).toEqual([[10], [11], [30]]);
    expect(ids(moveLesson(S, 30, -1))).toEqual([[10, 11], [30], []]);
    expect(moveLesson(S, 10, -1)).toBeNull();
    expect(moveLesson(S, 30, 1)).toBeNull();
    expect(ids(S)).toEqual([[10, 11], [], [30]]); // input untouched
  });
});

describe("quiz form", () => {
  it("sends only what the API accepts", () => {
    const form = quizToForm({
      id: 5, title: "Quiz ", pass_percentage: 70, max_attempts: null,
      questions: [{ id: 9, prompt: "2+2?", question_type: "single", explanation: "", points: 1, options: [{ id: 1, text: "4", is_correct: true }, { id: 2, text: "5", is_correct: false }] }],
    });
    expect(formToQuiz(form)).toEqual({
      title: "Quiz", pass_percentage: 70, max_attempts: null,
      questions: [{ prompt: "2+2?", question_type: "single", explanation: "", points: 1, options: [{ text: "4", is_correct: true }, { text: "5", is_correct: false }] }],
    });
  });

  it("keeps the options valid when the type changes", () => {
    const q = { question_type: "multiple", options: [{ text: "a", is_correct: false }, { text: "b", is_correct: true }, { text: "c", is_correct: true }] };
    expect(changeType(q, "single").options.map((o) => o.is_correct)).toEqual([false, true, false]);
    expect(changeType(q, "true_false").options.map((o) => [o.text, o.is_correct])).toEqual([["True", true], ["False", false]]);
  });
});
