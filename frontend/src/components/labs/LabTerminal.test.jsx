/**
 * FILE: src/components/labs/LabTerminal.test.jsx
 * PURPOSE: Terminal connection protocol with fake xterm and WebSocket.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

const terms = vi.hoisted(() => []);
vi.mock("@xterm/xterm", () => ({
  Terminal: class {
    constructor() { this.cols = 80; this.rows = 24; this.written = []; terms.push(this); }
    loadAddon() {} open() {} focus() {} attachCustomKeyEventHandler() {}
    onResize(fn) { this.resize = fn; }
    onData(fn) { this.data = fn; }
    write(bytes) { this.written.push(bytes); }
    dispose() { this.disposed = true; }
  },
}));
vi.mock("@xterm/addon-fit", () => ({ FitAddon: class { fit() {} } }));
vi.mock("../../services/labService", async (importOriginal) => ({ ...(await importOriginal()), labs: { terminalTicket: vi.fn() } }));

import { labs, terminalUrl } from "../../services/labService";
import LabTerminal from "./LabTerminal";

const sockets = [];
class FakeSocket {
  static OPEN = 1;
  constructor(url) { this.url = url; this.sent = []; this.readyState = 1; sockets.push(this); }
  send(text) { this.sent.push(JSON.parse(text)); }
  close() { this.closed = true; }
}

describe("LabTerminal", () => {
  beforeEach(() => {
    sockets.length = terms.length = 0;
    vi.stubGlobal("WebSocket", FakeSocket);
    labs.terminalTicket.mockReset().mockResolvedValue("one-time-ticket");
  });

  it("authenticates with the first message, never in the URL, and carries I/O", async () => {
    const { unmount } = render(<LabTerminal sessionId="abc" />);
    await waitFor(() => expect(sockets).toHaveLength(1));
    const [ws] = sockets;
    expect(ws.url).toBe(terminalUrl());
    expect(ws.url).toMatch(/^ws:.*\/api\/v1\/labs\/terminal$/);
    act(() => ws.onopen());
    expect(ws.sent[0]).toEqual({ type: "auth", ticket: "one-time-ticket", cols: 80, rows: 24 });
    act(() => ws.onmessage({ data: '{"type":"ready"}' }));
    expect(screen.getByRole("status")).toHaveTextContent("Connected");
    ws.onmessage({ data: new Uint8Array([104, 105]).buffer });
    expect([...terms[0].written[0]]).toEqual([104, 105]);
    terms[0].data("x".repeat(20000));
    expect(ws.sent.slice(1).map((m) => m.data.length)).toEqual([8000, 8000, 4000]);
    unmount();
    expect(ws.closed && terms[0].disposed).toBe(true);
  });

  it("explains a disconnect and reconnects with a new ticket", async () => {
    const onClosed = vi.fn();
    render(<LabTerminal sessionId="abc" onClosed={onClosed} />);
    await waitFor(() => expect(sockets).toHaveLength(1));
    act(() => { sockets[0].onmessage({ data: '{"type":"closed","reason":"session_ended"}' }); sockets[0].onclose(); });
    expect(screen.getByText("The lab session has ended.")).toBeInTheDocument();
    expect(onClosed).toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: "Reconnect" }));
    await waitFor(() => expect(sockets).toHaveLength(2));
    expect(labs.terminalTicket).toHaveBeenCalledTimes(2);
  });
});
