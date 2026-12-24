/**
 * FILE: src/pages/public/Contact.jsx
 *
 * PURPOSE:
 *   Contact form. The message is stored on the server (POST /contact) and an
 *   admin reads it under /app/admin/messages.
 *
 * NOTE:
 *   Success is shown only after the server confirmed it. On an error the text
 *   stays in the form. No reply is sent automatically, so none is promised.
 *
 * USED BY: App.jsx (route "/contact"). CONNECTIONS: services/contactService.js.
 */
import { useState } from "react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Button, Card, CardContent, CardHeader, CardTitle, FormField, Input, Select, Textarea } from "../../components/ui";
import { CONTACT_SUBJECTS, sendContactMessage } from "../../services/contactService";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import "./Contact.css";

const EMPTY = { name: "", email: "", subject: "general", message: "" };

function problems(form) {
  const found = {};
  if (form.name.trim().length < 2) found.name = "Enter your name.";
  if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) found.email = "Enter a valid e-mail address.";
  if (form.message.trim().length < 10) found.message = "Write at least 10 characters.";
  return found;
}

export function Contact() {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [state, setState] = useState({ sending: false, sent: false, error: "" });
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    const found = problems(form);
    setErrors(found);
    setState({ sending: false, sent: false, error: "" });
    if (Object.keys(found).length) return;
    setState({ sending: true, sent: false, error: "" });
    try {
      await sendContactMessage(form);
      setForm(EMPTY);
      setState({ sending: false, sent: true, error: "" });
    } catch (err) {
      setErrors(fieldErrorsFromApi(err));
      setState({ sending: false, sent: false, error: err.message });
    }
  };

  return (
    <div className="ca-container ca-page-stack ca-contact">
      <PageHeader
        eyebrow="Contact us"
        title="Talk to the CyberArena team"
        description="Questions about courses, labs or your account? Send us a message."
      />

      <div className="ca-contact__grid">
        <Card>
          <CardHeader><CardTitle>Before you write</CardTitle></CardHeader>
          <CardContent className="ca-contact__info">
            <p>An administrator reads every message and answers from their own mailbox. No automatic e-mail is sent.</p>
            <p>Forgot your password? Use “Forgot password” on the login page. We never ask for your password.</p>
            <p>Your name and e-mail address are used only to answer you. Administrators can delete the message afterwards.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Send a message</CardTitle></CardHeader>
          <CardContent>
            {state.sent && <Alert variant="success" title="Message sent">Thank you. Your message is in our inbox.</Alert>}
            {state.error && <Alert variant="error" title="Message not sent">{state.error}</Alert>}
            <form className="ca-contact__form" onSubmit={handleSubmit} noValidate>
              <FormField label="Full name" required id="contact-name" error={errors.name}>
                <Input id="contact-name" autoComplete="name" maxLength={120} required value={form.name} onChange={set("name")} />
              </FormField>
              <FormField label="Email" required id="contact-email" error={errors.email}>
                <Input id="contact-email" type="email" autoComplete="email" maxLength={255} required value={form.email} onChange={set("email")} />
              </FormField>
              <FormField label="Subject" id="contact-subject" error={errors.subject}>
                <Select id="contact-subject" value={form.subject} onChange={set("subject")}>
                  {CONTACT_SUBJECTS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                </Select>
              </FormField>
              <FormField label="Message" required id="contact-message" error={errors.message}>
                <Textarea id="contact-message" rows={6} maxLength={4000} required value={form.message} onChange={set("message")} />
              </FormField>
              <Button type="submit" fullWidth disabled={state.sending}>{state.sending ? "Sending…" : "Send message"}</Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
