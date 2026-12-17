import { useState } from "react";
import { Mail, MapPin, Phone } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Button } from "../../components/ui";
import { Alert, Card, CardContent, CardHeader, CardTitle, FormField, Input, Select, Textarea } from "../../components/ui";
import "./Contact.css";

const CONTACT_INFO = [
  { icon: Mail, label: "Email", value: "hello@cyberarena.local" },
  { icon: Phone, label: "Phone", value: "+1 (555) 000-0000" },
  { icon: MapPin, label: "Address", value: "Learning District, Cyber City" },
];

export function Contact() {
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    // No backend yet — just acknowledge the preview form.
    setSubmitted(true);
  };

  return (
    <div className="ca-container ca-page-stack ca-contact">
      <PageHeader
        eyebrow="Contact us"
        title="Talk to the CyberArena team"
        description="Questions about learning paths, accounts or partnerships? Send us a message."
      />

      <div className="ca-contact__grid">
        <div className="ca-contact__info">
          {CONTACT_INFO.map((c) => {
            const Icon = c.icon;
            return (
              <Card key={c.label}>
                <CardContent className="ca-contact__info-item">
                  <span className="ca-contact__info-icon">
                    <Icon size={20} />
                  </span>
                  <div>
                    <div className="ca-contact__info-label">{c.label}</div>
                    <div className="ca-contact__info-value">{c.value}</div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Send a message</CardTitle>
          </CardHeader>
          <CardContent>
            {submitted && (
              <Alert variant="success" title="Message received">
                Thanks for reaching out — this is a UI preview. Live messaging will be wired
                to the backend in a later module.
              </Alert>
            )}
            <form className="ca-contact__form" onSubmit={handleSubmit}>
              <FormField label="Full name" required id="contact-name">
                <Input id="contact-name" placeholder="Jane Doe" required />
              </FormField>
              <FormField label="Email" required id="contact-email">
                <Input id="contact-email" type="email" placeholder="jane@example.com" required />
              </FormField>
              <FormField label="Subject" id="contact-subject">
                <Select id="contact-subject" defaultValue="General">
                  <option>General</option>
                  <option>Account support</option>
                  <option>Partnerships</option>
                  <option>Bug report</option>
                </Select>
              </FormField>
              <FormField label="Message" required id="contact-message">
                <Textarea id="contact-message" placeholder="How can we help?" rows={5} required />
              </FormField>
              <Button type="submit" fullWidth>
                Send message
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}