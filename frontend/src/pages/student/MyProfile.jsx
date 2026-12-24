/**
 * FILE: src/pages/student/MyProfile.jsx
 *
 * PURPOSE:
 *   "My Profile" (spec page 19): picture, name, e-mail, biography, skills,
 *   learning statistics, completed courses, level and badges (Phase 8).
 *
 * FLOW:
 *   GET /me/profile -> view; "Edit profile" -> PATCH /me/profile;
 *   picture -> PUT/DELETE /me/profile/avatar (validated again on the server).
 *   Name and picture changes are pushed into the auth store so the header
 *   updates at once (userUpdated).
 */
import { useRef, useState } from "react";
import { useDispatch } from "react-redux";
import { Link } from "react-router-dom";
import { Award, Camera, GraduationCap, Mail, Trash2, X } from "lucide-react";

import { LevelCard } from "../../components/gamification/Badges";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Avatar, Badge, Button, Card, CardContent, FormField, Input, Spinner, StatCard, Textarea } from "../../components/ui";
import { account } from "../../services/accountService";
import { formatMinutes } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import { userUpdated } from "../../store/slices/authSlice";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import "./MyProfile.css";

const MAX_AVATAR = 512 * 1024;
const ACCEPT = "image/png,image/jpeg,image/webp";

function ProfileEditor({ profile, onSaved, onCancel }) {
  const [form, setForm] = useState({ full_name: profile.user.full_name, bio: profile.bio, skills: profile.skills });
  const [skill, setSkill] = useState("");
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  const addSkill = () => {
    const value = skill.trim();
    if (value && !form.skills.some((s) => s.toLowerCase() === value.toLowerCase()) && form.skills.length < 20) {
      setForm((f) => ({ ...f, skills: [...f.skills, value.slice(0, 40)] }));
    }
    setSkill("");
  };

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setErrors({});
    setMessage("");
    try {
      onSaved(await account.updateProfile(form));
    } catch (err) {
      setErrors(fieldErrorsFromApi(err));
      setMessage(err.message);
      setSaving(false);
    }
  };

  return (
    <form className="ca-profile-form" onSubmit={submit} noValidate>
      {message && <Alert variant="error">{message}</Alert>}
      <FormField id="full_name" label="Full name" required error={errors.full_name}>
        <Input id="full_name" value={form.full_name} maxLength={120} hasError={Boolean(errors.full_name)}
          onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))} />
      </FormField>
      <FormField id="bio" label="Biography" hint={`${form.bio.length}/1000`} error={errors.bio}>
        <Textarea id="bio" value={form.bio} maxLength={1000} rows={4} placeholder="What are you learning, and why?"
          onChange={(e) => setForm((f) => ({ ...f, bio: e.target.value }))} />
      </FormField>
      <FormField id="skill" label="Skills" hint="Press Enter to add (up to 20)." error={errors.skills}>
        <div className="ca-skill-input">
          <Input id="skill" value={skill} maxLength={40} placeholder="e.g. Linux"
            onChange={(e) => setSkill(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addSkill(); } }} />
          <Button type="button" variant="outline" onClick={addSkill} disabled={!skill.trim()}>Add</Button>
        </div>
      </FormField>
      {form.skills.length > 0 && (
        <ul className="ca-skills">
          {form.skills.map((s) => (
            <li key={s} className="ca-skill">
              {s}
              <button type="button" aria-label={`Remove ${s}`} onClick={() => setForm((f) => ({ ...f, skills: f.skills.filter((x) => x !== s) }))}>
                <X size={12} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="ca-profile-form__actions">
        <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save profile"}</Button>
        <Button type="button" variant="ghost" onClick={onCancel} disabled={saving}>Cancel</Button>
      </div>
    </form>
  );
}

function AvatarControl({ profile, onChanged }) {
  const input = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const choose = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!ACCEPT.split(",").includes(file.type)) return setError("Choose a PNG, JPEG or WebP image.");
    if (file.size > MAX_AVATAR) return setError("Images must be 512 kB or smaller.");
    setBusy(true);
    setError("");
    try {
      onChanged(await account.uploadAvatar(file));
    } catch (err) {
      setError(err.details?.avatar?.[0] || err.message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      onChanged(await account.removeAvatar());
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ca-profile-avatar">
      <Avatar name={profile.user.full_name} src={profile.avatar_url} size={96} />
      <input ref={input} type="file" accept={ACCEPT} hidden onChange={choose} aria-label="Upload profile picture" />
      <div className="ca-profile-avatar__actions">
        <Button size="sm" variant="outline" onClick={() => input.current?.click()} disabled={busy}>
          <Camera size={14} aria-hidden="true" /> {profile.avatar_url ? "Change" : "Upload"}
        </Button>
        {profile.avatar_url && (
          <Button size="sm" variant="ghost" onClick={remove} disabled={busy} aria-label="Remove profile picture">
            <Trash2 size={14} aria-hidden="true" />
          </Button>
        )}
      </div>
      {error && <p className="ca-profile-avatar__error" role="alert">{error}</p>}
    </div>
  );
}

export function MyProfile() {
  const dispatch = useDispatch();
  const { data: profile, error, loading, setData } = useAsync(() => account.profile(), []);
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState("");

  if (loading && !profile) return <Spinner fullPage label="Loading profile…" />;
  if (error) return <Alert variant="error" title="Could not load your profile">{error.message}</Alert>;

  const apply = (next, message) => {
    setData(next);
    dispatch(userUpdated({ full_name: next.user.full_name, avatar_url: next.avatar_url }));
    setSaved(message);
  };

  const { stats } = profile;

  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Account" title="My profile" description="How you appear on CyberArena, and your learning so far." />
      {saved && <Alert variant="success">{saved}</Alert>}

      <Card>
        <CardContent>
          <div className="ca-profile-head">
            <AvatarControl profile={profile} onChanged={(p) => apply(p, "Profile picture updated.")} />
            <div className="ca-profile-head__info">
              {editing ? (
                <ProfileEditor profile={profile} onCancel={() => setEditing(false)}
                  onSaved={(p) => { apply(p, "Profile saved."); setEditing(false); }} />
              ) : (
                <>
                  <h2 className="ca-profile-name">{profile.user.full_name}</h2>
                  <p className="ca-profile-meta"><Mail size={14} aria-hidden="true" /> {profile.user.email}</p>
                  <p className="ca-profile-meta">
                    Member since {new Date(profile.member_since).toLocaleDateString(undefined, { month: "long", year: "numeric" })} ·{" "}
                    <Badge variant={profile.is_public ? "success" : "neutral"}>{profile.is_public ? "Public profile" : "Private profile"}</Badge>
                  </p>
                  <p className="ca-profile-bio">{profile.bio || "No biography yet."}</p>
                  {profile.skills.length > 0 && (
                    <ul className="ca-skills">{profile.skills.map((s) => <li key={s} className="ca-skill">{s}</li>)}</ul>
                  )}
                  <div className="ca-profile-form__actions">
                    <Button variant="outline" onClick={() => { setSaved(""); setEditing(true); }}>Edit profile</Button>
                    <Link className="ca-text-link" to="/app/student/settings">Privacy settings</Link>
                    <Link className="ca-text-link" to={`/app/student/learners/${profile.user.id}`}>What others see</Link>
                  </div>
                </>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="ca-grid ca-grid-4">
        <StatCard label="Courses completed" value={stats.completed_courses} caption={`${stats.enrolled_courses} enrolled`} icon={GraduationCap} />
        <StatCard label="Lessons completed" value={stats.completed_lessons} caption={`${formatMinutes(stats.learning_minutes)} of learning`} />
        <StatCard label="Quizzes passed" value={stats.quiz.quizzes_passed} caption={`${stats.quiz.attempts} attempts`} />
        <StatCard label="Average quiz score" value={stats.quiz.average_best_score === null ? "—" : `${stats.quiz.average_best_score}%`} caption="Best attempt per quiz" />
      </div>

      <div className="ca-dash-grid-2">
        <Card>
          <CardContent>
            <h2 className="ca-settings__title">Completed courses</h2>
            {profile.completed_courses.length === 0 ? (
              <p className="ca-profile-meta">None yet — finish every lesson of a course to complete it.</p>
            ) : (
              <ul className="ca-profile-courses">
                {profile.completed_courses.map((c) => (
                  <li key={c.slug}>
                    <Link className="ca-text-link" to={`/app/student/courses/${c.slug}`}>{c.title}</Link>
                    <span className="ca-profile-meta">{new Date(c.completed_at).toLocaleDateString()}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardContent>
            <h2 className="ca-settings__title"><Award size={16} aria-hidden="true" /> Achievements</h2>
            <LevelCard level={profile.level} />
            {profile.achievements.length > 0 && <ul className="ca-skills">{profile.achievements.map((a) => <li key={a.id} className="ca-skill">{a.title}</li>)}</ul>}
            <p className="ca-profile-meta"><Link className="ca-text-link" to="/app/student/achievements">All badges and certificates</Link></p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
