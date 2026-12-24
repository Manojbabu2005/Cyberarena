/**
 * FILE: src/components/analytics/Retention.jsx
 * PURPOSE: Do new students come back? One row per week of registration, one
 * column per week since joining (Phase 8). "—" = that week is not over yet, or
 * nobody registered. The shade repeats the number and carries no extra meaning.
 */
import { Alert, Card, CardContent, CardHeader, CardTitle, Spinner } from "../ui";
import { useAsync } from "../../hooks/useAsync";
import { analytics } from "../../services/manageService";
import "../gamification/Gamification.css";
import "../ui/Table.css";

const day = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export function Retention() {
  const { data, error } = useAsync(() => analytics.retention(), []);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading retention…" />;
  const columns = Array.from({ length: data.weeks }, (_, i) => i);
  return (
    <Card>
      <CardHeader><CardTitle>Student retention, last {data.weeks} weeks</CardTitle></CardHeader>
      <CardContent>
        <div className="ca-table-wrap" role="group" aria-label="Table" tabIndex={0}>
          <table className="ca-table ca-retention">
            <thead><tr><th>Registered in the week of</th><th>Students</th>{columns.map((i) => <th key={i}>Week {i + 1}</th>)}</tr></thead>
            <tbody>
              {[...data.cohorts].reverse().map((c) => (
                <tr key={c.week_start}>
                  <td>{day(c.week_start)}</td><td>{c.students}</td>
                  {columns.map((i) => {
                    const cell = c.weeks[i];
                    if (!cell) return <td key={i}>—</td>;
                    return <td key={i} title={`${cell.active} of ${c.students} students`} style={{ background: `rgba(37, 99, 235, ${(cell.percent / 100) * 0.3})` }}>{cell.percent}%</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="ca-insight-note">Share of students who completed a lesson, took a quiz, submitted a flag or started a lab in that week after joining. Weeks start on Monday (UTC). “—” means the week is not over yet or nobody registered.</p>
      </CardContent>
    </Card>
  );
}
