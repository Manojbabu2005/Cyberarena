/**
 * FILE: src/pages/student/NetworkView.jsx
 *
 * PURPOSE:
 *   Page 23 — Network View (Phase 6): machines, addresses and connections of
 *   the learner's own latest session of this lab. The API returns nothing
 *   about other sessions or the host.
 *
 * CONNECTIONS: services/labService.js (sessions, network).
 */
import { Link, useParams } from "react-router-dom";
import { Monitor, Network, Server } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle, EmptyState, Spinner, Table } from "../../components/ui";
import { labs, SESSION_LABEL, SESSION_VARIANT } from "../../services/labService";
import { useAsync } from "../../hooks/useAsync";
import "./Ctf.css";
import "./Labs.css";

export function NetworkView() {
  const { id: slug } = useParams();
  const { data, error, loading } = useAsync(async () => {
    const [latest] = await labs.sessions(slug);
    return latest ? labs.network(latest.id) : null;
  }, [slug]);
  if (loading) return <Spinner label="Loading network…" />;

  return (
    <div className="ca-page-stack">
      <Link to={`/app/labs/${slug}/workspace`} className="ca-ctf-back">Back to workspace</Link>
      <PageHeader eyebrow="Virtual labs" title="Network View" description="The machines in your own lab session." />
      {error && <Alert variant="error">{error.message}</Alert>}
      {!error && !data && <EmptyState icon={Network} title="No session yet"><Link to={`/app/labs/${slug}`}>Start the lab</Link> to see its network.</EmptyState>}
      {data && (
        <>
          <Card>
            <CardHeader>
              <div>
                <CardTitle>{data.session.lab.title}</CardTitle>
                <CardDescription>{data.networked ? `Private network ${data.subnet}` : "This machine has no network connection."}</CardDescription>
              </div>
              <Badge variant={SESSION_VARIANT[data.session.status]}>{SESSION_LABEL[data.session.status]}</Badge>
            </CardHeader>
            <CardContent>
              <ul className={`ca-topo${data.links.length ? " ca-topo--linked" : ""}`} aria-label="Topology">
                {data.machines.map((m) => {
                  const Icon = m.role === "server" ? Server : Monitor;
                  return (
                    <li key={m.name} className="ca-topo__node">
                      <Icon size={28} aria-hidden="true" />
                      <strong>{m.name}</strong>
                      <code>{m.ip_address || "no address"}</code>
                      <Badge variant={m.status === "running" ? "success" : "neutral"}>{m.status}</Badge>
                    </li>
                  );
                })}
              </ul>
              <p className="ca-muted">No internet access, and no route to other students or to the host computer.</p>
            </CardContent>
          </Card>
          <Table
            columns={[
              { key: "name", header: "Machine" },
              { key: "role", header: "Role", render: (m) => (m.role === "server" ? "Target server" : "Your workstation") },
              { key: "ip", header: "IP address", render: (m) => m.ip_address || "—" },
              { key: "links", header: "Connected to", render: (m) => data.links.flatMap((l) => (l.from === m.name ? [l.to] : l.to === m.name ? [l.from] : [])).join(", ") || "—" },
              { key: "terminal", header: "Terminal", render: (m) => (m.has_terminal ? "Yes" : "No") },
            ]}
            rows={data.machines}
          />
        </>
      )}
    </div>
  );
}
