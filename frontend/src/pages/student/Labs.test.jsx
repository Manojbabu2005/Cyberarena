/**
 * FILE: src/pages/student/Labs.test.jsx
 * PURPOSE: Student lab pages with a mocked API and terminal.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/labService", async (importOriginal) => ({
  ...(await importOriginal()),
  labs: { list: vi.fn(), get: vi.fn(), start: vi.fn(), sessions: vi.fn(), session: vi.fn(), stop: vi.fn(), reset: vi.fn(), network: vi.fn(), answer: vi.fn(), hint: vi.fn() },
}));
vi.mock("../../components/labs/LabTerminal", () => ({ default: ({ sessionId }) => <div>terminal {sessionId}</div> }));

import { labs } from "../../services/labService";
import { LabDetails } from "./LabDetails";
import { LabResults } from "./LabResults";
import { CurrentLab, formatRemaining, LabWorkspace } from "./LabWorkspace";
import { NetworkView } from "./NetworkView";
import { PracticeLabs } from "./PracticeLabs";
import { renderWithProviders, studentUser } from "../../test/utils";

const state = { auth: { user: studentUser, status: "authenticated", error: null } };
const LAB = {
  id: 1, slug: "files", title: "Linux files", summary: "s", description: "About", instructions: "Look around", objectives: ["Find files"], prerequisites: "",
  category: "linux-fundamentals", category_label: "Linux fundamentals", difficulty: "beginner", estimated_minutes: 25, points: 25, task_count: 2,
  machine_count: 1, my_status: "not_started", my_attempts: 0, my_best_score: null, access: { allowed: true, reason: null }, course: null, status: "published",
  limits: { duration_minutes: 45, cpu_millis: 500, memory_mb: 128 }, tasks: [{ position: 1, title: "Count", points: 10 }], active_session: null,
};
const now = Date.now();
const SESSION = {
  id: "abc", lab: { slug: "files", title: "Linux files" }, status: "running", server_time: new Date(now).toISOString(),
  started_at: new Date(now - 60000).toISOString(), expires_at: new Date(now + 30 * 60000).toISOString(), ended_at: null, end_reason: null,
  reset_count: 0, score_percent: 0, tasks_completed: 0, tasks_total: 1, instructions: "Look around", idle_timeout_minutes: 20,
  tasks: [{ id: 7, position: 1, title: "Count", instructions: "How many?", points: 10, solved: false, attempts: 0, has_hint: true, hint: null }],
};
const solved = { ...SESSION, score_percent: 100, tasks_completed: 1, tasks: [{ ...SESSION.tasks[0], solved: true }] };
const page = (ui, options) => renderWithProviders(ui, { preloadedState: state, ...options });
const openWorkspace = async (session = SESSION) => {
  labs.get.mockResolvedValue({ ...LAB, active_session: session });
  labs.session.mockResolvedValue(session);
  page(<LabWorkspace />, { route: "/labs/files/workspace", path: "/labs/:id/workspace" });
  await screen.findByText("terminal abc");
};

describe("Virtual lab pages", () => {
  beforeEach(() => vi.resetAllMocks());

  it("lists labs, links to details and shows the open lab", async () => {
    labs.list.mockResolvedValue({ labs: [LAB, { ...LAB, id: 2, slug: "x", title: "Locked lab", access: { allowed: false, reason: "Enrol" } }],
      categories: [{ slug: "dns", label: "DNS" }], active_session: SESSION });
    page(<PracticeLabs />);
    expect(await screen.findByRole("link", { name: "Linux files" })).toHaveAttribute("href", "/app/labs/files");
    expect(screen.getByText("Enrolment needed")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return to the workspace" })).toHaveAttribute("href", "/app/labs/files/workspace");
    await userEvent.selectOptions(screen.getByLabelText("Category"), "dns");
    expect(labs.list).toHaveBeenLastCalledWith({ category: "dns" });
  });

  it("starts a lab, and shows the server's reason when it cannot", async () => {
    labs.get.mockResolvedValue(LAB);
    labs.start.mockRejectedValueOnce({ message: "All lab machines are in use." }).mockResolvedValueOnce(SESSION);
    page(<LabDetails />, { route: "/labs/files", path: "/labs/:id" });
    const button = await screen.findByRole("button", { name: /start lab/i });
    await userEvent.click(button);
    expect(await screen.findByText("All lab machines are in use.")).toBeInTheDocument();
    await userEvent.click(button);
    expect(labs.start).toHaveBeenCalledTimes(2);
  });

  it("does not offer Start without access or while another lab is open", async () => {
    labs.get.mockResolvedValue({ ...LAB, access: { allowed: false, reason: "Enrol in “C”." } });
    const { unmount } = page(<LabDetails />, { route: "/labs/files", path: "/labs/:id" });
    expect(await screen.findByRole("button", { name: /start lab/i })).toBeDisabled();
    expect(screen.getByText(/Enrol in/)).toBeInTheDocument();
    unmount();
    labs.get.mockResolvedValue({ ...LAB, active_session: { ...SESSION, lab: { slug: "other", title: "Other" } } });
    page(<LabDetails />, { route: "/labs/files", path: "/labs/:id" });
    expect(await screen.findByRole("button", { name: /start lab/i })).toBeDisabled();
    expect(screen.getByText("Lab open: Other")).toBeInTheDocument();
  });

  it("checks answers on the server, reveals hints and finishes", async () => {
    await openWorkspace();
    expect(screen.getByRole("timer")).toHaveTextContent(/^(30:00|29:5\d)$/);
    labs.answer.mockResolvedValueOnce({ correct: false, message: "Not correct yet." }).mockResolvedValueOnce({ correct: true, message: "Correct! +10 points." });
    const input = screen.getByLabelText("Answer for task 1");
    await userEvent.type(input, "5");
    await userEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText("Not correct yet.")).toBeInTheDocument();
    labs.hint.mockResolvedValue("use find");
    labs.session.mockResolvedValue({ ...SESSION, tasks: [{ ...SESSION.tasks[0], hint: "use find" }] });
    await userEvent.click(screen.getByRole("button", { name: /show hint/i }));
    expect(await screen.findByText("use find")).toBeInTheDocument();
    labs.session.mockResolvedValue(solved);
    await userEvent.clear(input);
    await userEvent.type(input, "6");
    await userEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(labs.answer).toHaveBeenLastCalledWith("abc", 7, "6");
    labs.stop.mockResolvedValue({ ...solved, status: "completed", end_reason: "student_stopped" });
    await userEvent.click(await screen.findByRole("button", { name: "Finish lab" }));
    expect(await screen.findByText("Lab ended")).toBeInTheDocument();
    expect(screen.queryByText("terminal abc")).not.toBeInTheDocument();
  });

  it("asks before reset and stop", async () => {
    await openWorkspace();
    await userEvent.click(screen.getByRole("button", { name: "Reset" }));
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(labs.reset).not.toHaveBeenCalled();
    labs.reset.mockResolvedValue({ ...SESSION, reset_count: 1 });
    await userEvent.click(screen.getByRole("button", { name: "Reset" }));
    await userEvent.click(screen.getByRole("button", { name: "Reset lab" }));
    await waitFor(() => expect(labs.reset).toHaveBeenCalledWith("abc"));
    expect(await screen.findByText("terminal abc")).toBeInTheDocument();
  });

  it("explains when nothing is running", async () => {
    labs.get.mockResolvedValue(LAB);
    const { unmount } = page(<LabWorkspace />, { route: "/labs/files/workspace", path: "/labs/:id/workspace" });
    expect(await screen.findByText("This lab is not running")).toBeInTheDocument();
    unmount();
    labs.list.mockResolvedValue({ labs: [], categories: [], active_session: null });
    page(<CurrentLab />);
    expect(await screen.findByRole("link", { name: "Choose a lab to start" })).toBeInTheDocument();
  });

  it("shows only the session's own network", async () => {
    labs.sessions.mockResolvedValue([SESSION]);
    labs.network.mockResolvedValue({ session: SESSION, subnet: "172.20.0.0/16", networked: true, internet_access: false, links: [{ from: "workstation", to: "web01" }],
      machines: [{ name: "workstation", role: "workstation", ip_address: "172.20.0.2", has_terminal: true, status: "running" }, { name: "web01", role: "server", ip_address: "172.20.0.1", has_terminal: false, status: "running" }] });
    page(<NetworkView />, { route: "/labs/files/network", path: "/labs/:id/network" });
    expect(await screen.findByText("Private network 172.20.0.0/16")).toBeInTheDocument();
    expect(labs.network).toHaveBeenCalledWith("abc");
    expect(screen.getAllByText("172.20.0.1")).toHaveLength(2);
  });

  it("summarises results without counting failed starts", async () => {
    const ended = { ...SESSION, ended_at: new Date(now).toISOString() };
    labs.sessions.mockResolvedValue([
      { ...ended, id: "1", status: "completed", score_percent: 100, end_reason: "student_stopped" },
      { ...ended, id: "2", status: "failed", score_percent: 0, end_reason: "start_failed" },
    ]);
    page(<LabResults />, { route: "/labs/files/results", path: "/labs/:id/results" });
    expect(await screen.findByText("Results: Linux files")).toBeInTheDocument();
    expect(screen.getByText("Finished attempts").closest(".ca-stat-card")).toHaveTextContent("1");
    expect(screen.getByText("The environment could not be started.")).toBeInTheDocument();
  });

  it("formats the remaining time", () => {
    expect([formatRemaining(3725000), formatRemaining(59000), formatRemaining(-5)]).toEqual(["1:02:05", "00:59", "00:00"]);
  });
});
