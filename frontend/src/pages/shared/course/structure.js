/**
 * FILE: src/pages/shared/course/structure.js
 *
 * PURPOSE:
 *   Pure helpers for the order of modules and lessons and for quizzes, kept
 *   apart from the components so they are easy to test (Phase 7).
 */

/** Course tree -> the body of PUT /manage/courses/:id/structure. */
export const toStructure = (modules) => modules.map((m) => ({ id: m.id, lesson_ids: m.lessons.map((l) => l.id) }));

const swap = (list, a, b) => list.map((item, i) => (i === a ? list[b] : i === b ? list[a] : item));

/** Move a module up (-1) or down (+1); null when it is already at the end. */
export function moveModule(structure, moduleId, step) {
  const from = structure.findIndex((m) => m.id === moduleId);
  const to = from + step;
  return from < 0 || to < 0 || to >= structure.length ? null : swap(structure, from, to);
}

/** Move a lesson; at the edge of its module it continues in the neighbouring module. */
export function moveLesson(structure, lessonId, step) {
  const m = structure.findIndex((x) => x.lesson_ids.includes(lessonId));
  if (m < 0) return null;
  const ids = structure[m].lesson_ids;
  const from = ids.indexOf(lessonId);
  const to = from + step;
  if (to >= 0 && to < ids.length) return structure.map((x, i) => (i === m ? { ...x, lesson_ids: swap(ids, from, to) } : x));
  const target = structure[m + step];
  if (!target) return null;
  return structure.map((x) => {
    if (x.id === structure[m].id) return { ...x, lesson_ids: ids.filter((id) => id !== lessonId) };
    if (x.id === target.id) return { ...x, lesson_ids: step < 0 ? [...x.lesson_ids, lessonId] : [lessonId, ...x.lesson_ids] };
    return x;
  });
}

export const allLessons = (course) => course.modules.flatMap((m) => m.lessons);

// ---------------------------------------------------------------- quizzes
export const QUESTION_TYPES = { single: "One correct answer", multiple: "Several correct answers", true_false: "True or false" };

let nextKey = 1;
/** React needs a stable key while questions and options are added and removed. */
const keyed = (item) => ({ ...item, key: nextKey++ });

export const newOption = (text = "", is_correct = false) => keyed({ text, is_correct });
export const newQuestion = () =>
  keyed({ prompt: "", question_type: "single", explanation: "", points: 1, options: [newOption("", true), newOption()] });

export function quizToForm(quiz) {
  if (!quiz) return { title: "Knowledge check", pass_percentage: 70, max_attempts: "", questions: [newQuestion()] };
  return {
    title: quiz.title, pass_percentage: quiz.pass_percentage, max_attempts: quiz.max_attempts ?? "",
    questions: quiz.questions.map((q) => keyed({
      prompt: q.prompt, question_type: q.question_type, explanation: q.explanation || "", points: q.points,
      options: q.options.map((o) => newOption(o.text, o.is_correct)),
    })),
  };
}

export function formToQuiz(form) {
  return {
    title: form.title.trim(), pass_percentage: Number(form.pass_percentage),
    max_attempts: form.max_attempts === "" ? null : Number(form.max_attempts),
    questions: form.questions.map((q) => ({
      prompt: q.prompt.trim(), question_type: q.question_type, explanation: q.explanation, points: Number(q.points),
      options: q.options.map((o) => ({ text: o.text.trim(), is_correct: o.is_correct })),
    })),
  };
}

/** Changing the type keeps the text but makes the options fit the new type. */
export function changeType(question, type) {
  if (type === "true_false") return { ...question, question_type: type, options: [newOption("True", true), newOption("False")] };
  if (type === "multiple") return { ...question, question_type: type };
  const first = Math.max(0, question.options.findIndex((o) => o.is_correct));
  return { ...question, question_type: type, options: question.options.map((o, i) => ({ ...o, is_correct: i === first })) };
}
