/**
 * FILE: src/pages/public/CertificatePage.jsx
 *
 * PURPOSE:
 *   Certificate view and public check (Phase 8):
 *     /certificates          enter a code
 *     /certificates/<code>   the certificate, or "revoked" / "not found"
 *   No login, so an employer can check it. What is shown always comes from the
 *   server, never from the link. "Print or save as PDF" uses the browser.
 */
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Printer } from "lucide-react";

import { Logo } from "../../components/Logo";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Button, Card, CardContent, FormField, Input, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { gamification } from "../../services/gamificationService";
import "../../components/gamification/Gamification.css";

const longDate = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });

function CodeForm({ initial = "" }) {
  const navigate = useNavigate();
  const [code, setCode] = useState(initial);
  return (
    <Card className="ca-no-print">
      <CardContent>
        <form className="ca-cert-form" onSubmit={(e) => { e.preventDefault(); navigate(`/certificates/${encodeURIComponent(code.trim())}`); }}>
          <FormField id="cert-code" label="Certificate code"><Input id="cert-code" value={code} maxLength={30} placeholder="CA-XXXX-XXXX-XXXX-XXXX" onChange={(e) => setCode(e.target.value)} /></FormField>
          <Button type="submit" disabled={!code.trim()}>Check</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function Certificate({ code }) {
  const { data: c, error } = useAsync(() => gamification.verify(code), [code]);
  if (error) {
    return (
      <>
        <Alert variant="error" title={error.status === 404 ? "Not found" : "Could not check the certificate"}>
          {error.status === 404 ? "CyberArena has not issued a certificate with this code." : error.message}
        </Alert>
        <CodeForm initial={code} />
      </>
    );
  }
  if (!c) return <Spinner label="Checking certificate…" />;
  if (!c.valid) {
    return <Alert variant="error" title="This certificate was revoked">Code {c.code} was revoked on {longDate(c.revoked_at)} and is no longer valid.</Alert>;
  }
  return (
    <>
      <div className="ca-no-print"><Alert variant="success" title="Valid certificate">Issued by CyberArena on {longDate(c.issued_at)}.</Alert></div>
      <article className="ca-cert" aria-label="Certificate">
        <Logo />
        <span className="ca-cert__kind">Certificate of completion</span>
        <p>This confirms that</p>
        <h2 className="ca-cert__name">{c.learner_name}</h2>
        <p>completed every lesson of the course</p>
        <p className="ca-cert__course">{c.course_title}</p>
        <dl className="ca-cert__facts">
          <div><dt>Completed on</dt><dd>{longDate(c.completed_at)}</dd></div>
          {c.instructor_name && <div><dt>Instructor</dt><dd>{c.instructor_name}</dd></div>}
          <div><dt>Certificate code</dt><dd><code>{c.code}</code></dd></div>
        </dl>
        <p className="ca-level__meta">Check this certificate at {window.location.origin}/certificates</p>
      </article>
      <div className="ca-no-print"><Button onClick={() => window.print()}><Printer size={16} aria-hidden="true" /> Print or save as PDF</Button></div>
    </>
  );
}

export function CertificatePage() {
  const { code } = useParams();
  return (
    <div className="ca-container ca-page-stack ca-cert-page">
      <div className="ca-no-print"><PageHeader title="Certificate check" description="Every CyberArena certificate has a code. Enter it to see whether it is real." /></div>
      {code ? <Certificate key={code} code={code} /> : <CodeForm />}
    </div>
  );
}
