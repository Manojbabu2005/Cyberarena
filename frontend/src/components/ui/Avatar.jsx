/**
 * FILE: src/components/ui/Avatar.jsx
 * PURPOSE: Profile picture, or the user's initials when there is none.
 */
import "./Avatar.css";

export function initials(name = "") {
  return name.split(" ").filter(Boolean).map((n) => n[0]).slice(0, 2).join("").toUpperCase() || "?";
}

export function Avatar({ name, src, size = 36 }) {
  const style = { width: size, height: size, fontSize: Math.max(11, Math.round(size / 2.8)) };
  return src ? (
    <img className="ca-avatar" src={src} alt="" style={style} />
  ) : (
    <span className="ca-avatar ca-avatar--initials" style={style} aria-hidden="true">{initials(name)}</span>
  );
}
