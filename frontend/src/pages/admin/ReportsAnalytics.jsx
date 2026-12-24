/**
 * FILE: src/pages/admin/ReportsAnalytics.jsx
 *
 * PURPOSE:
 *   Page 30 (admin) — reports as tables with CSV download, and the audit log
 *   (Phase 7). ?report=<name> selects one.
 *
 * GOOD TO KNOW:
 *   The screen shows the first 200 rows; the CSV file contains all of them.
 *   Every download is recorded in the audit log, because the student report
 *   contains names and e-mail addresses.
 */
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Download } from "lucide-react";

import { Retention } from "../../components/analytics/Retention";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Button, Card, CardContent, CardHeader, CardTitle, Spinner, Table, Tabs } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { adminService } from "../../services/adminService";
import { analytics, plural, saveBlob } from "../../services/manageService";
import { StatusBadge } from "../shared/ChallengeManagement";
import "../../components/analytics/CourseInsights.css";

const REPORTS = [
  ["courses", "Courses"], ["challenges", "Challenges"], ["labs", "Labs"], ["students", "Students"],
  ["instructors", "Instructors"], ["achievements", "Achievements"], ["growth", "User growth"], ["retention", "Retention"], ["activity", "Activity"], ["audit", "Audit log"],
];

function cell(key, value) {
  if (value === null || value === "") return "—";
  if (key === "status") return <StatusBadge status={value} />;
  return typeof value === "number" ? value.toLocaleString() : value;
}

function Report({ name }) {
  const { data, error } = useAsync(() => analytics.report(name), [name]);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  if (error) return <Alert variant="error" title="Could not load the report">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading report…" />;
  const download = async () => {
    setBusy(true);
    setProblem("");
    try {
      saveBlob(await analytics.reportCsv(name), `cyberarena-${name}-${data.generated_at.slice(0, 10)}.csv`);
    } catch {
      setProblem("The file could not be created. Please try again."); // the error body is a Blob, not JSON
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card>
      <CardHeader>
        <CardTitle>{data.title}</CardTitle>
        <Button size="sm" variant="outline" disabled={busy || data.total === 0} onClick={download}><Download size={14} aria-hidden="true" /> {busy ? "Preparing…" : "Download CSV"}</Button>
      </CardHeader>
      <CardContent>
        {problem && <Alert variant="error">{problem}</Alert>}
        <Table rows={data.rows} emptyMessage="No data for this report yet."
          columns={data.columns.map(({ key, label }) => ({ key, header: label, render: (row) => cell(key, row[key]) }))} />
        <p className="ca-insight-note">
          {data.total > data.rows.length ? `First ${data.rows.length} of ${data.total} rows; the CSV file has all of them.` : `${plural(data.total, "row")}.`} “—” means there is no data to calculate from.
        </p>
      </CardContent>
    </Card>
  );
}

function AuditLog() {
  const [page, setPage] = useState(1);
  const { data, error, loading } = useAsync(() => adminService.listAuditLogs({ page, per_page: 50 }), [page]);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading audit log…" />;
  const pages = data.pagination;
  return (
    <Card>
      <CardHeader><CardTitle>Audit log</CardTitle></CardHeader>
      <CardContent>
        <div className={loading ? "ca-refreshing" : ""}>
          <Table rows={data.items} emptyMessage="No events recorded yet." columns={[
            { key: "created_at", header: "Time", render: (a) => new Date(a.created_at).toLocaleString() },
            { key: "action", header: "Event", render: (a) => <code>{a.action}</code> },
            { key: "actor", header: "By", render: (a) => a.actor || "—" },
            { key: "target", header: "Target", render: (a) => (a.target_type ? `${a.target_type} ${a.target_id ?? ""}` : "—") },
          ]} />
        </div>
        {pages.pages > 1 && (
          <div className="ca-insight-pager">
            <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
            <span>Page {pages.page} of {pages.pages}</span>
            <Button size="sm" variant="outline" disabled={page >= pages.pages} onClick={() => setPage(page + 1)}>Next</Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function ReportsAnalytics() {
  const [params, setParams] = useSearchParams();
  const name = REPORTS.some(([key]) => key === params.get("report")) ? params.get("report") : "courses";
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Administration" title="Reports and analytics" description="Live figures from the database. Download any report as a CSV file for Excel." />
      <Tabs label="Reports" items={REPORTS} value={name} onChange={(report) => setParams({ report })} />
      {name === "audit" && <AuditLog />}
      {name === "retention" && <Retention />}
      {name !== "audit" && name !== "retention" && <Report key={name} name={name} />}
    </div>
  );
}
