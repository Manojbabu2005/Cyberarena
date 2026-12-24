/**
 * FILE: src/pages/shared/CourseManagement.jsx
 *
 * PURPOSE:
 *   Page 27 — course authoring, shared by instructors (own courses) and
 *   administrators (all courses) (Phase 7).
 *
 * URL:
 *   ?edit=new | <id>      which course
 *   &tab=details|content|learners|analytics
 *   &lesson=<id>          open one lesson (inside "content")
 *   Notifications and the review queue link straight to ?edit=<id>.
 *
 * CONNECTIONS:
 *   services/manageService.js; parts in ./course/; wrapped by
 *   pages/instructor/CourseManagement.jsx and pages/admin/CourseManagement.jsx.
 */
import { useCallback, useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { useSearchParams } from "react-router-dom";
import { ArrowLeft, Plus } from "lucide-react";

import { CourseInsights, LearnerTable } from "../../components/analytics/CourseInsights";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, Modal, Select, Spinner, Table, Tabs } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { manageCourses } from "../../services/manageService";
import { pushToast } from "../../store/slices/uiSlice";
import { StatusBadge } from "./ChallengeManagement";
import { CourseForm } from "./course/CourseForm";
import { CourseWorkflow } from "./course/CourseWorkflow";
import { Curriculum } from "./course/Curriculum";
import { LessonEditor } from "./course/LessonEditor";
import { allLessons } from "./course/structure";
import "./course/Course.css";

const EDITABLE = new Set(["draft", "rejected"]);
const TABS = [["details", "Details"], ["content", "Modules and lessons"], ["learners", "Learners"], ["analytics", "Analytics"]];
const CLEAN = { details: false, lesson: false, quiz: false };

function Editor({ id, isAdmin }) {
  const isNew = id === "new";
  const dispatch = useDispatch();
  const [params, setParams] = useSearchParams();
  const course = useAsync(() => (isNew ? Promise.resolve(null) : manageCourses.get(id)), [id]);
  const options = useAsync(() => manageCourses.options(), []);
  const [dirty, setDirty] = useState(CLEAN);
  const [leaveTo, setLeaveTo] = useState(null); // target waiting for "discard changes?"
  const unsaved = Object.values(dirty).some(Boolean);
  const mark = useCallback((part, value) => setDirty((d) => (d[part] === value ? d : { ...d, [part]: value })), []);

  useEffect(() => {
    if (!unsaved) return undefined;
    const warn = (e) => e.preventDefault(); // the browser asks before closing or reloading
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [unsaved]);

  const open = (target) => { setDirty(CLEAN); setLeaveTo(null); setParams(target); };
  const go = (target) => (unsaved ? setLeaveTo(target) : open(target));

  const error = course.error || options.error;
  if (error) return <Alert variant="error" title="Could not load this course">{error.message}</Alert>;
  if ((!isNew && !course.data) || !options.data) return <Spinner label="Loading course…" />;

  const data = course.data;
  const editable = !data || EDITABLE.has(data.status);
  const locked = !isAdmin && !editable;
  const tab = isNew ? "details" : params.get("tab") || "details";
  const lesson = data && allLessons(data).find((l) => String(l.id) === params.get("lesson"));
  const saved = (result) => {
    dispatch(pushToast({ title: isNew ? "Course created" : "Course saved", variant: "success" }));
    if (isNew) open({ edit: String(result.id), tab: "content" });
    else course.setData(result);
  };

  return (
    <div className="ca-page-stack">
      <div><Button variant="ghost" size="sm" onClick={() => go({})}><ArrowLeft size={14} aria-hidden="true" /> All courses</Button></div>
      {data && <Tabs label="Course" items={TABS} value={tab} onChange={(key) => go({ edit: id, tab: key })} />}
      {locked && (tab === "details" || tab === "content") && (
        <Alert variant="info">This course is in review or published, so only an administrator can change it.</Alert>
      )}
      {tab === "details" && (
        <div className={data ? "ca-cm-layout" : ""}>
          <Card>
            <CardHeader><CardTitle>{isNew ? "New course" : data.title}</CardTitle></CardHeader>
            <CardContent>
              <CourseForm key={data?.id || "new"} course={data} options={options.data} isAdmin={isAdmin} locked={locked} onSaved={saved} onDirty={(d) => mark("details", d)} />
            </CardContent>
          </Card>
          {data && <CourseWorkflow course={data} isAdmin={isAdmin} editable={editable} unsaved={unsaved} onChange={course.setData} onArchived={() => open({})} />}
        </div>
      )}
      {tab === "content" && !lesson && (
        <Curriculum course={data} locked={locked} onChange={course.setData} onReload={course.reload}
          onOpenLesson={(lessonId) => go({ edit: id, tab: "content", lesson: String(lessonId) })} />
      )}
      {tab === "content" && lesson && (
        <LessonEditor key={lesson.id} course={data} lesson={lesson} locked={locked} onChange={course.setData} onReload={course.reload} onDirty={mark}
          onBack={() => go({ edit: id, tab: "content" })} />
      )}
      {tab === "learners" && <LearnerTable courseId={data.id} />}
      {tab === "analytics" && <CourseInsights courseId={data.id} />}
      <Modal open={!!leaveTo} onClose={() => setLeaveTo(null)} title="Discard unsaved changes?"
        footer={<><Button variant="outline" onClick={() => setLeaveTo(null)}>Keep editing</Button><Button variant="danger" onClick={() => open(leaveTo)}>Discard changes</Button></>}>
        What you typed since the last save will be lost.
      </Modal>
    </div>
  );
}

export function CourseList({ isAdmin }) {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") || "";
  const { data, error, loading } = useAsync(() => manageCourses.list(status ? { status } : {}), [status]);
  const columns = [
    { key: "title", header: "Course", render: (c) => <button type="button" className="ca-cm-link" onClick={() => setParams({ edit: String(c.id) })}>{c.title}</button> },
    { key: "status", header: "Status", render: (c) => <StatusBadge status={c.status} /> },
    { key: "category", header: "Category", render: (c) => c.category?.name || "—" },
    { key: "difficulty", header: "Difficulty" },
    { key: "lesson_count", header: "Lessons" },
    { key: "quiz_count", header: "Quizzes" },
    ...(isAdmin ? [{ key: "instructor", header: "Instructor", render: (c) => c.instructor?.full_name || "—" }] : []),
  ];
  return (
    <>
      <div className="ca-filters">
        <Select aria-label="Status" value={status} onChange={(e) => setParams(e.target.value ? { status: e.target.value } : {})}>
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="pending_review">In review</option>
          <option value="rejected">Needs changes</option>
          <option value="published">Published</option>
        </Select>
      </div>
      {error && <Alert variant="error">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading courses…" />}
      {data && data.length === 0 && !status && (
        <EmptyState title="No courses yet" action={<Button onClick={() => setParams({ edit: "new" })}>Create the first one</Button>}>
          A course starts as a draft. {isAdmin ? "Publish it when it is ready." : "Submit it for review when it is ready."}
        </EmptyState>
      )}
      {data && (data.length > 0 || status) && <Card><CardContent><Table columns={columns} rows={data} emptyMessage="No courses with this status." /></CardContent></Card>}
    </>
  );
}

/** `extra` lets the admin page add its own tabs next to the list. */
export function CourseManagement({ role, extra = null }) {
  const isAdmin = role === "admin";
  const [params, setParams] = useSearchParams();
  const editing = params.get("edit");
  const showList = !editing && !extra?.active;
  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow={isAdmin ? "Administration" : "Teaching"}
        title="Course management"
        description={isAdmin ? "Review, publish and edit every course, and organise learning paths and categories." : "Write courses with lessons and quizzes, then submit them for review."}
        actions={showList && <Button onClick={() => setParams({ edit: "new" })}><Plus size={16} aria-hidden="true" /> New course</Button>}
      />
      {!editing && extra?.tabs}
      {editing && <Editor key={editing} id={editing} isAdmin={isAdmin} />}
      {showList && <CourseList isAdmin={isAdmin} />}
      {!editing && extra?.content}
    </div>
  );
}
