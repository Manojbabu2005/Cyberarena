/**
 * FILE: src/services/events.js
 *
 * PURPOSE:
 *   announceResult(result): used after actions the server may answer with a
 *   notification or a new badge (Phase 8).
 *     "ca:notifications-changed"  the header bell reloads its count
 *     "ca:achievements"           AppLayout shows a toast per new badge
 *   Returns the result unchanged, so it fits into a .then() chain.
 */
export function announceResult(result) {
  window.dispatchEvent(new Event("ca:notifications-changed"));
  if (result?.new_achievements?.length) window.dispatchEvent(new CustomEvent("ca:achievements", { detail: result.new_achievements }));
  return result;
}
