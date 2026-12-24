/**
 * FILE: src/pages/student/Settings.jsx
 *
 * PURPOSE:
 *   Account settings. The *Security* section is real (Phase 2):
 *     * change password  -> POST /auth/change-password (logs out other devices)
 *     * active sessions  -> GET /auth/sessions, DELETE /auth/sessions/:id
 *   Preferences (Phase 4):
 *     * notifications    -> GET/PUT /me/notification-preferences
 *     * privacy          -> PATCH /me/profile {is_public, show_on_leaderboard}
 *   Data export and account deletion are not implemented; an admin can
 *   deactivate an account (docs/PROJECT_STATUS.md, known limitations).
 */
import { useCallback, useEffect, useState } from "react";
import { useDispatch } from "react-redux";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, FormField, Input, Spinner } from "../../components/ui";
import { account, notifications } from "../../services/accountService";
import { useAsync } from "../../hooks/useAsync";
import { authService } from "../../services/authService";
import { setAccessToken } from "../../services/apiClient";
import { sessionRefreshed } from "../../store/slices/authSlice";
import { pushToast } from "../../store/slices/uiSlice";
import { fieldErrorsFromApi, passwordProblems } from "../../utils/formErrors";

const EMPTY = { current_password: "", new_password: "", confirm_password: "" };

function ChangePasswordCard({ onChanged }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    const next = {};
    const pw = passwordProblems(form.new_password);
    if (pw) next.new_password = pw;
    if (form.new_password !== form.confirm_password) next.confirm_password = "Passwords do not match.";
    setErrors(next);
    if (Object.keys(next).length) return;
    setSaving(true);
    try {
      const data = await authService.changePassword(form);
      setAccessToken(data.access_token);
      dispatch(sessionRefreshed(data.user));
      setForm(EMPTY);
      dispatch(pushToast({ title: "Password changed", message: "Other devices were signed out.", variant: "success" }));
      onChanged();
    } catch (err) {
      const fieldErrors = fieldErrorsFromApi(err);
      setErrors(Object.keys(fieldErrors).length ? fieldErrors : { current_password: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <CardContent>
        <h2 className="ca-settings__title">Change password</h2>
        <form className="ca-settings__form" onSubmit={submit} noValidate>
          <FormField label="Current password" required id="cp-current" error={errors.current_password}>
            <Input id="cp-current" type="password" autoComplete="current-password" value={form.current_password} onChange={update("current_password")} />
          </FormField>
          <FormField label="New password" required id="cp-new" error={errors.new_password} hint="At least 8 characters, with a letter and a number">
            <Input id="cp-new" type="password" autoComplete="new-password" value={form.new_password} onChange={update("new_password")} />
          </FormField>
          <FormField label="Confirm new password" required id="cp-confirm" error={errors.confirm_password}>
            <Input id="cp-confirm" type="password" autoComplete="new-password" value={form.confirm_password} onChange={update("confirm_password")} />
          </FormField>
          <Button type="submit" disabled={saving || !form.current_password}>{saving ? "Saving…" : "Update password"}</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function SessionsCard({ reloadKey }) {
  const dispatch = useDispatch();
  const [sessions, setSessions] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setSessions(await authService.listSessions());
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, reloadKey]);

  const revoke = async (id) => {
    try {
      await authService.revokeSession(id);
      dispatch(pushToast({ title: "Session signed out", variant: "success" }));
      load();
    } catch (err) {
      dispatch(pushToast({ title: "Could not sign out session", message: err.message, variant: "error" }));
    }
  };

  return (
    <Card>
      <CardContent>
        <h2 className="ca-settings__title">Active sessions</h2>
        {error && <Alert variant="error">{error}</Alert>}
        {!sessions && !error && <Spinner label="Loading sessions…" />}
        {sessions && (
          <ul className="ca-settings__sessions">
            {sessions.map((s) => (
              <li key={s.id}>
                <div>
                  <strong>{s.user_agent || "Unknown device"}</strong>
                  <span>{s.ip_address || "unknown IP"} · expires {new Date(s.expires_at).toLocaleString()}</span>
                </div>
                {s.current ? <Badge variant="success">This device</Badge> : (
                  <Button size="sm" variant="outline" onClick={() => revoke(s.id)}>Sign out</Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function Toggle({ id, label, hint, checked, disabled, onChange }) {
  return (
    <label className="ca-toggle" htmlFor={id}>
      <input id={id} type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      <span>
        <span className="ca-toggle__label">{label}</span>
        {hint && <span className="ca-toggle__hint">{hint}</span>}
      </span>
    </label>
  );
}

function NotificationPreferencesCard() {
  const dispatch = useDispatch();
  const { data: prefs, error, loading, setData } = useAsync(() => notifications.preferences(), []);
  const [saving, setSaving] = useState(null);

  const change = async (type, enabled) => {
    setSaving(type);
    try {
      setData(await notifications.savePreferences({ [type]: enabled }));
      dispatch(pushToast({ title: "Notification preferences saved", variant: "success" }));
    } catch (err) {
      dispatch(pushToast({ title: "Could not save", message: err.message, variant: "error" }));
    } finally {
      setSaving(null);
    }
  };

  return (
    <Card>
      <CardContent>
        <h2 className="ca-settings__title">Notifications</h2>
        <p className="ca-settings__note">In-app notifications only; e-mail delivery of these is not available yet.</p>
        {error && <Alert variant="error">{error.message}</Alert>}
        {loading && !prefs && <Spinner label="Loading preferences…" />}
        {prefs?.map((p) => (
          <Toggle key={p.type} id={`notif-${p.type}`} label={p.label} checked={p.enabled}
            disabled={p.mandatory || saving !== null}
            hint={p.mandatory ? "Always on: security-related messages." : undefined}
            onChange={(enabled) => change(p.type, enabled)} />
        ))}
      </CardContent>
    </Card>
  );
}

function PrivacyCard() {
  const dispatch = useDispatch();
  const { data: profile, error, loading, setData } = useAsync(() => account.profile(), []);
  const [saving, setSaving] = useState(false);

  const change = async (field, value) => {
    setSaving(true);
    try {
      setData(await account.updateProfile({ [field]: value }));
      dispatch(pushToast({ title: "Privacy settings saved", variant: "success" }));
    } catch (err) {
      dispatch(pushToast({ title: "Could not save", message: err.message, variant: "error" }));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <CardContent>
        <h2 className="ca-settings__title">Privacy</h2>
        {error && <Alert variant="error">{error.message}</Alert>}
        {loading && !profile && <Spinner label="Loading…" />}
        {profile && (
          <>
            <Toggle id="privacy-public" label="Public profile" checked={profile.is_public} disabled={saving}
              hint="Signed-in users can open your profile from the leaderboard: name, picture, biography, skills, badges and completed courses. Your e-mail is never shown."
              onChange={(v) => change("is_public", v)} />
            <Toggle id="privacy-leaderboard" label="Show me on the leaderboard" checked={profile.show_on_leaderboard} disabled={saving}
              hint="When off, others do not see your rank, points or level."
              onChange={(v) => change("show_on_leaderboard", v)} />
          </>
        )}
      </CardContent>
    </Card>
  );
}

export function Settings() {
  const [reloadKey, setReloadKey] = useState(0);
  return (
    <div className="ca-settings">
      <PageHeader eyebrow="Account" title="Settings" description="Security, notification and privacy preferences." />
      <div className="ca-settings__grid">
        <ChangePasswordCard onChanged={() => setReloadKey((k) => k + 1)} />
        <SessionsCard reloadKey={reloadKey} />
      </div>
      <div className="ca-settings__grid">
        <NotificationPreferencesCard />
        <PrivacyCard />
      </div>
    </div>
  );
}
