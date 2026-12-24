/**
 * FILE: src/pages/admin/ContactMessages.jsx
 *
 * PURPOSE:
 *   Inbox of the public contact form: read, answer in your own mail program,
 *   mark as handled, or delete for good. Admins only (server rule).
 *
 * CONNECTIONS:
 *   services/adminService.js -> /admin/contact-messages; Contact.jsx writes the
 *   messages. The text is shown as plain text: strangers wrote it.
 */
import { useState } from "react";
import { Mail } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, EmptyState, Select, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { adminService } from "../../services/adminService";
import { ConfirmButton } from "../shared/course/ConfirmButton";
import "../../components/gamification/Gamification.css";
import "./ContactMessages.css";

export function ContactMessages() {
  const [filter, setFilter] = useState({ status: "new", page: 1 });
  const [problem, setProblem] = useState("");
  const { data, error, reload } = useAsync(() => adminService.listMessages({ page: filter.page, ...(filter.status && { status: filter.status }) }), [filter]);

  const run = async (action) => {
    setProblem("");
    try {
      await action();
      // The last message of a page is gone: go back one page instead of showing nothing.
      if (data.items.length === 1 && filter.page > 1) setFilter((f) => ({ ...f, page: f.page - 1 }));
      else await reload();
    } catch (err) {
      setProblem(err.message);
    }
  };

  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Admin" title="Contact Messages" description="Messages from the public contact form. Answer from your own mailbox, then mark the message as handled." />
      <div className="ca-messages__bar">
        <Select aria-label="Show" value={filter.status} onChange={(e) => setFilter({ status: e.target.value, page: 1 })}>
          <option value="new">New messages</option>
          <option value="handled">Handled messages</option>
          <option value="">All messages</option>
        </Select>
        {data && <span>{data.new_count} new</span>}
      </div>
      {(problem || error) && <Alert variant="error">{problem || error.message}</Alert>}
      {!data && !error && <Spinner label="Loading messages…" />}
      {data?.items.length === 0 && <EmptyState icon={Mail} title="No messages">There is nothing to show for this filter.</EmptyState>}
      {data?.items.length > 0 && (
        <ul className="ca-news">
          {data.items.map((m) => (
            <li key={m.id}>
              <Card><CardContent>
                <div className="ca-news__head">
                  <h2>{m.name}</h2>
                  <Badge variant="blue">{m.subject_label}</Badge>
                  <Badge variant={m.status === "new" ? "warning" : "success"}>{m.status === "new" ? "New" : "Handled"}</Badge>
                </div>
                <p className="ca-messages__text">{m.message}</p>
                <p className="ca-news__meta">
                  {m.email} · {new Date(m.created_at).toLocaleString()}
                  {m.handled_at && ` · handled ${m.handled_by ? `by ${m.handled_by} ` : ""}${new Date(m.handled_at).toLocaleString()}`}
                </p>
                <div className="ca-messages__actions">
                  <a href={`mailto:${encodeURIComponent(m.email)}?subject=${encodeURIComponent(`CyberArena: ${m.subject_label}`)}`}>Answer by e-mail</a>
                  <Button size="sm" variant="outline" onClick={() => run(() => adminService.setMessageStatus(m.id, m.status === "new" ? "handled" : "new"))}>
                    {m.status === "new" ? "Mark as handled" : "Mark as new"}
                  </Button>
                  <ConfirmButton label={`Delete message from ${m.name}`} onConfirm={() => run(() => adminService.deleteMessage(m.id))} />
                </div>
              </CardContent></Card>
            </li>
          ))}
        </ul>
      )}
      {data?.pagination.pages > 1 && (
        <div className="ca-messages__bar">
          <Button size="sm" variant="outline" disabled={filter.page <= 1} onClick={() => setFilter((f) => ({ ...f, page: f.page - 1 }))}>Previous</Button>
          <span>Page {data.pagination.page} of {data.pagination.pages}</span>
          <Button size="sm" variant="outline" disabled={filter.page >= data.pagination.pages} onClick={() => setFilter((f) => ({ ...f, page: f.page + 1 }))}>Next</Button>
        </div>
      )}
    </div>
  );
}
