/**
 * FILE: src/pages/shared/course/CourseWorkflow.jsx
 *
 * PURPOSE:
 *   Status, review and publishing of a course (Phase 7):
 *     draft / needs changes --submit--> in review --approve--> published
 *                                                 --request changes--> needs changes
 *   Instructors submit; only administrators approve, reject and unpublish
 *   (enforced by the server).
 */
import { useState } from "react";
import { useDispatch } from "react-redux";

import { Alert, Button, Card, CardContent, CardHeader, CardTitle, FormField, Textarea } from "../../../components/ui";
import { timeAgo } from "../../../services/accountService";
import { manageCourses } from "../../../services/manageService";
import { pushToast } from "../../../store/slices/uiSlice";
import { firstMessage } from "../../../utils/formErrors";
import { StatusBadge } from "../ChallengeManagement";
import { ConfirmButton } from "./ConfirmButton";

export function CourseWorkflow({ course, isAdmin, editable, unsaved, onChange, onArchived }) {
  const dispatch = useDispatch();
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const act = async (fn, title, done = onChange) => {
    setBusy(true);
    setError("");
    try {
      const result = await fn();
      dispatch(pushToast({ title, variant: "success" }));
      setNote("");
      done(result);
    } catch (err) {
      setError(firstMessage(err.details) || err.message);
    } finally {
      setBusy(false);
    }
  };
  const { id, status } = course;
  return (
    <Card>
      <CardHeader><CardTitle>Review and publishing</CardTitle><StatusBadge status={status} /></CardHeader>
      <CardContent>
        {error && <Alert variant="error">{error}</Alert>}
        {unsaved && <Alert variant="warning">You have unsaved changes. Save them first.</Alert>}
        <FormField id="cw-note" label="Note" hint={isAdmin ? "Required when requesting changes; sent to the instructor." : "Optional message for the reviewer."}>
          <Textarea id="cw-note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} maxLength={2000} />
        </FormField>
        <div className="ca-cm-actions">
          {!isAdmin && editable && <Button disabled={busy || unsaved} onClick={() => act(() => manageCourses.submit(id, note), "Submitted for review")}>Submit for review</Button>}
          {isAdmin && status !== "published" && (
            <>
              <Button disabled={busy || unsaved} onClick={() => act(() => manageCourses.review(id, "approve", note), "Course published")}>Approve and publish</Button>
              <Button variant="outline" disabled={busy || unsaved} onClick={() => act(() => manageCourses.review(id, "reject", note), "Changes requested")}>Request changes</Button>
            </>
          )}
          {isAdmin && status === "published" && (
            <Button variant="outline" disabled={busy || unsaved} onClick={() => act(() => manageCourses.unpublish(id, note), "Course unpublished")}>Unpublish</Button>
          )}
          {(isAdmin || editable) && (
            <ConfirmButton label="Archive course" confirmLabel="Really archive?" disabled={busy}
              onConfirm={() => act(() => manageCourses.archive(id), "Course archived", onArchived)}>Archive</ConfirmButton>
          )}
        </div>
        {course.approvals?.length > 0 && (
          <ul className="ca-cm-history">
            {course.approvals.map((a, i) => (
              <li key={i}><strong>{a.action}</strong> by {a.actor || "unknown"} · {timeAgo(a.created_at)}{a.note ? ` — “${a.note}”` : ""}</li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
