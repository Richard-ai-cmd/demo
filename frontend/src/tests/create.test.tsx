import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

beforeEach(() => {
  localStorage.setItem("access_token", "token");
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          id: "task-1",
          prompt: "make a dodger",
          status: "succeeded",
          progress: 100,
          logs: "[\"Task created\"]",
          result_game_id: "game-1",
          error_message: null
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));
});

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("create page submits a prompt and displays succeeded task", async () => {
  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));
  await waitFor(() => expect(screen.getByText("Status: succeeded")).toBeInTheDocument());
  expect(screen.getByText("Play generated game")).toBeInTheDocument();
});

test("create page blocks unauthenticated users", () => {
  localStorage.clear();
  history.pushState({}, "", "/create");
  render(<App />);
  expect(screen.getByRole("heading", { name: "Login" })).toBeInTheDocument();
});

test("create page can retry a failed generation task", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/generation-tasks/task-1/retry")) {
      return {
        ok: true,
        json: async () => ({
          id: "task-2",
          prompt: "make a dodger",
          status: "succeeded",
          progress: 100,
          logs: "[\"Retried task\", \"Game published\"]",
          result_game_id: "game-2",
          error_message: null
        })
      };
    }
    if (url.includes("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          id: "task-1",
          prompt: "make a dodger",
          status: "failed",
          progress: 40,
          logs: "[\"Task created\", \"Generation failed\"]",
          result_game_id: null,
          error_message: "Generation failed"
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getByText("Status: failed")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /retry generation/i }));

  await waitFor(() => expect(screen.getByText("Status: succeeded")).toBeInTheDocument());
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/generation-tasks/task-1/retry",
    expect.objectContaining({ method: "POST" })
  );
});
