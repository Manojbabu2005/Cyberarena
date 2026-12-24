/**
 * FILE: src/components/labs/LabTerminal.jsx
 *
 * PURPOSE:
 *   The browser terminal: xterm.js draws it, a WebSocket carries it.
 *
 * CONNECTION STEPS:
 *   1. POST .../terminal-ticket (normal login) -> one-time ticket
 *   2. open the WebSocket and send {type: "auth", ticket} as first message
 *   3. binary messages are terminal output; keystrokes go out as
 *      {type: "input"}; size changes as {type: "resize"}
 *
 *   The shell runs in the student's own lab container. Nothing is ever
 *   executed on the server itself or in the browser.
 *
 * KEYBOARD: Shift+Tab leaves the terminal, so keyboard users are not trapped.
 *
 * CONNECTIONS: pages/student/LabWorkspace.jsx (lazy-loaded),
 *   backend/app/services/lab_terminal.py (the other end).
 */
import { useEffect, useRef, useState } from "react";
import { FitAddon } from "@xterm/addon-fit";
import { Terminal } from "@xterm/xterm";
import "@xterm/xterm/css/xterm.css";

import { Button } from "../ui";
import { labs, terminalUrl } from "../../services/labService";

const CLOSE_MESSAGE = {
  shell_exited: "The shell has ended.",
  session_ended: "The lab session has ended.",
  reset: "The lab was reset.",
  too_many_terminals: "This lab is already open in two other tabs.",
  unauthorized: "The terminal could not be authorised.",
  unavailable: "The terminal is not available right now.",
};
const INPUT_CHUNK = 8000; // the server refuses very large messages

const token = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || undefined;

export default function LabTerminal({ sessionId, onClosed }) {
  const host = useRef(null);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState({ status: "connecting", message: "" });

  useEffect(() => {
    let disposed = false;
    let ws = null;
    let reason = null;
    setState({ status: "connecting", message: "" });

    const fontFamily = token("--ca-font-mono") || "monospace";
    const term = new Terminal({
      cursorBlink: true,
      fontFamily,
      fontSize: 14,
      scrollback: 2000,
      theme: { background: token("--ca-terminal-bg"), foreground: token("--ca-terminal-text"), cursor: token("--ca-terminal-prompt") },
    });
    const fit = new FitAddon();
    term.loadAddon(fit);
    term.open(host.current);
    term.attachCustomKeyEventHandler((e) => !(e.key === "Tab" && e.shiftKey));

    const send = (message) => ws?.readyState === WebSocket.OPEN && ws.send(JSON.stringify(message));
    const resize = () => {
      try {
        fit.fit();
      } catch {
        // the element is not visible yet
      }
    };
    resize();
    // The columns were measured with the fallback font if our web font is still
    // loading; its letters are wider, so the last column would be cut off.
    // xterm measures again only when the option changes, hence the two steps.
    document.fonts?.load(`14px ${fontFamily}`).then((faces) => {
      if (disposed || !faces.length) return;
      term.options.fontFamily = "monospace";
      term.options.fontFamily = fontFamily;
      resize();
    }).catch(() => {}); // offline: the fallback font stays
    term.onResize(({ cols, rows }) => send({ type: "resize", cols, rows }));
    term.onData((text) => {
      for (let i = 0; i < text.length; i += INPUT_CHUNK) send({ type: "input", data: text.slice(i, i + INPUT_CHUNK) });
    });
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(resize);
    observer?.observe(host.current);

    const closed = (message) => {
      if (disposed) return;
      setState({ status: "closed", message });
      onClosed?.();
    };

    labs.terminalTicket(sessionId).then((ticket) => {
      if (disposed) return;
      ws = new WebSocket(terminalUrl());
      ws.binaryType = "arraybuffer";
      ws.onopen = () => send({ type: "auth", ticket, cols: term.cols, rows: term.rows });
      ws.onmessage = (event) => {
        if (typeof event.data !== "string") {
          term.write(new Uint8Array(event.data));
          return;
        }
        const message = JSON.parse(event.data);
        if (message.type === "ready") {
          setState({ status: "ready", message: "" });
          term.focus();
        } else if (message.type === "closed") {
          reason = message.reason;
        }
      };
      ws.onclose = () => closed(CLOSE_MESSAGE[reason] || "The terminal was disconnected.");
    }).catch((err) => closed(err.message));

    return () => {
      disposed = true;
      observer?.disconnect();
      ws?.close();
      term.dispose();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, attempt]);

  return (
    <div className="ca-term">
      <div className="ca-term__bar">
        <span>student@workstation</span>
        <span role="status">{{ connecting: "Connecting…", ready: "Connected", closed: "Disconnected" }[state.status]}</span>
      </div>
      <div className="ca-term__screen" ref={host} aria-label="Lab terminal" />
      {state.status === "closed" && (
        <div className="ca-term__closed">
          <span>{state.message}</span>
          <Button size="sm" onClick={() => setAttempt((n) => n + 1)}>Reconnect</Button>
        </div>
      )}
    </div>
  );
}
