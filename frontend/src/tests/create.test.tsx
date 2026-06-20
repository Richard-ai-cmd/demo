import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

const originalScrollIntoView = Element.prototype.scrollIntoView;

function mockScrollIntoView() {
  const scrolledElements: Element[] = [];
  const scrollIntoView = vi.fn(function (this: Element) {
    scrolledElements.push(this);
  });
  Object.defineProperty(Element.prototype, "scrollIntoView", {
    configurable: true,
    value: scrollIntoView
  });
  return { scrolledElements, scrollIntoView };
}

function taskResponse(overrides = {}) {
  return {
    id: "task-1",
    prompt: "make a dodger",
    status: "succeeded",
    status_message: "Draft saved",
    progress: 100,
    logs: JSON.stringify([
      { agent: "Orchestrator", phase: "queued", status: "completed", message: "Task queued" },
      { agent: "Asset Agent", phase: "assets", status: "completed", message: "Assets prepared" },
      { agent: "Design Agent", phase: "design", status: "completed", message: "Design prepared" },
      { agent: "Programming Agent", phase: "programming", status: "completed", message: "Programming completed" },
      { agent: "QA Agent", phase: "qa", status: "completed", message: "QA completed" },
      { agent: "Storage Agent", phase: "storage", status: "completed", message: "Artifact stored" },
      { agent: "Orchestrator", phase: "draft", status: "completed", message: "Draft saved" }
    ]),
    result_game_id: "game-1",
    publication_status: "draft",
    error_message: null,
    artifact_manifest: {
      schema_version: "gameweb.bundle.v1",
      storage: {
        provider: "local",
        bucket: "gameweb-test",
        objects: {
          "index.html": {
            key: "games/task-1/index.html",
            url: "https://oss.example.com/gameweb-test/games/task-1/index.html"
          }
        }
      },
      agent: { mode: "template-agent", template: "dodger" },
      cost: { estimated_tokens: 420, estimated_usd: 0 },
      version: { number: 1, remix_of: null },
      assets: [{ id: "asset-1", file_name: "concept.png", file_type: "image/png", file_url: "/assets/uploads/concept.png" }]
    },
    ...overrides
  };
}

function gameResponse(overrides = {}) {
  return {
    id: "game-history-1",
    title: "Maze Runner",
    description: "Generated maze game.",
    author_id: "author-1",
    author_name: "Creator",
    cover_url: "/cover.svg",
    play_url: "/assets/games/game-history-1/index.html",
    tags: ["Arcade"],
    status: "draft",
    play_count: 9,
    like_count: 2,
    favorite_count: 3,
    liked: false,
    favorited: false,
    published_at: null,
    source_prompt: null,
    ...overrides
  };
}

beforeEach(() => {
  localStorage.setItem("access_token", "token");
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => taskResponse()
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({ id: "task-history-1", prompt: "older maze idea", result_game_id: "game-history-1" })
          ]
        })
      };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({ items: [gameResponse({ status: "published", published_at: "2026-06-19T10:00:00Z" })] })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));
});

test("create page displays multi-agent GDD and QA metadata", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => taskResponse({
          artifact_manifest: {
            schema_version: "gameweb.bundle.v1",
            storage: {
              provider: "local",
              bucket: "gameweb-test",
              objects: {
                "index.html": { key: "games/task-1/index.html", url: "https://oss.example.com/gameweb-test/games/task-1/index.html" }
              }
            },
            agent: {
              mode: "multi-agent-html5",
              template: "arcade-dodger",
              repair_attempts: 1,
              max_repair_attempts: 2
            },
            gdd: {
              schema_version: "gameweb.gdd.v1",
              title: "Meteor Dodge",
              genre: "arcade-dodger",
              target: "html5-single-file"
            },
            qa: {
              passed: true,
              checks: ["doctype-present", "restart-control-present", "external-network-blocked"],
              failed_checks: [],
              html_bytes: 12000
            },
            cost: { estimated_tokens: 760, estimated_usd: 0 },
            version: { number: 1, remix_of: null },
            assets: []
          }
        })
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Meteor Dodge" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getByText("GDD: Meteor Dodge")).toBeInTheDocument());
  expect(screen.getAllByText("multi-agent-html5").length).toBeGreaterThan(0);
  expect(screen.getByText("arcade-dodger -> html5-single-file")).toBeInTheDocument();
  expect(screen.getByText("QA: passed")).toBeInTheDocument();
  expect(screen.getByText("3 checks, 12000 bytes")).toBeInTheDocument();
  expect(screen.getByText("Repairs")).toBeInTheDocument();
  expect(screen.getByText("1 / 2")).toBeInTheDocument();
});

test("create page displays agent execution records during generation", async () => {
  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Meteor Dodge" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getByText("Agent execution record")).toBeInTheDocument());
  expect(screen.getAllByText("Orchestrator").length).toBeGreaterThan(0);
  expect(screen.getByText("Design Agent")).toBeInTheDocument();
  expect(screen.getByText("Programming Agent")).toBeInTheDocument();
  expect(screen.getByText("QA Agent")).toBeInTheDocument();
  expect(screen.getByText("Storage Agent")).toBeInTheDocument();
  expect(screen.getAllByText("Design prepared").length).toBeGreaterThan(0);
  expect(screen.getAllByText("Programming completed").length).toBeGreaterThan(0);
  expect(screen.getAllByText("QA completed").length).toBeGreaterThan(0);
  expect(document.querySelector(".task-log")).toBeNull();
});

afterEach(() => {
  vi.useRealTimers();
  localStorage.clear();
  vi.unstubAllGlobals();
  Object.defineProperty(Element.prototype, "scrollIntoView", {
    configurable: true,
    value: originalScrollIntoView
  });
});

test("create page submits a prompt and displays succeeded task", async () => {
  history.pushState({}, "", "/create");
  render(<App />);
  expect(screen.getByText("For MVP delivery, the Agent chooses a stable template, writes bundle files, records metadata, and saves the result as a draft for manual publishing.")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Meteor Dodge" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));
  await waitFor(() => expect(screen.getAllByText("Draft saved").length).toBeGreaterThan(0));
  expect(screen.queryByText("Play generated game")).not.toBeInTheDocument();
});

test("create page automatically refreshes a running generation task", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => taskResponse({
          id: "task-running-1",
          status: "running",
          status_message: "Generating bundle",
          progress: 20,
          result_game_id: null,
          logs: "[\"Task created\"]",
          artifact_manifest: { schema_version: "gameweb.bundle.v1" }
        })
      };
    }
    if (url.endsWith("/api/generation-tasks/task-running-1")) {
      return {
        ok: true,
        json: async () => taskResponse({
          id: "task-running-1",
          status: "succeeded",
          status_message: "Draft saved",
          progress: 100,
          result_game_id: "game-polled-1",
          publication_status: "draft",
          logs: "[\"Task created\", \"Game saved as draft\"]"
        })
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Polling Game" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a game with visible progress" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getAllByText("Generating bundle").length).toBeGreaterThan(0));
  await waitFor(() => expect(screen.getAllByText("Draft saved").length).toBeGreaterThan(0), { timeout: 1600 });
  expect(screen.queryByText("Play generated game")).not.toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/generation-tasks/task-running-1",
    expect.anything()
  );
});

test("create page replaces the temporary task with the real pollable task", async () => {
  let resolveCreate: (value: unknown) => void = () => undefined;
  const createPromise = new Promise((resolve) => {
    resolveCreate = resolve;
  });
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      await createPromise;
      return {
        ok: true,
        json: async () => taskResponse({
          id: "task-running-real",
          status: "running",
          status_message: "Task queued",
          progress: 10,
          result_game_id: null,
          logs: "[\"Task queued\"]",
          artifact_manifest: { schema_version: "gameweb.bundle.v1" }
        })
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Real Task" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a real task id visible" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  expect(screen.getAllByText("Request sent").length).toBeGreaterThan(0);

  await act(async () => {
    resolveCreate(undefined);
  });

  await waitFor(() => expect(screen.queryByText("Request sent")).not.toBeInTheDocument());
  expect(screen.getByLabelText("Generation task history").textContent).toContain("1");
});

test("create page immediately shows generation task progress after generate click", async () => {
  let resolveCreate: (value: unknown) => void = () => undefined;
  const createPromise = new Promise((resolve) => {
    resolveCreate = resolve;
  });
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      await createPromise;
      return { ok: true, json: async () => taskResponse() };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Instant Task" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make progress visible immediately" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  expect(screen.getAllByText("Request sent").length).toBeGreaterThan(0);
  expect(screen.getByText("Task queued")).toBeInTheDocument();

  resolveCreate(undefined);
  await waitFor(() => expect(screen.getAllByText("Draft saved").length).toBeGreaterThan(0));
});

test("create page does not poll a local temporary generation task", async () => {
  vi.useFakeTimers();
  let resolveCreate: (value: unknown) => void = () => undefined;
  const createPromise = new Promise((resolve) => {
    resolveCreate = resolve;
  });
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      await createPromise;
      return { ok: true, json: async () => taskResponse() };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: false, status: 404, text: async () => JSON.stringify({ detail: "Task not found" }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Instant Task" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make progress visible immediately" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await act(async () => {
    await vi.advanceTimersByTimeAsync(1200);
  });

  expect(fetchMock.mock.calls.some(([input]) => String(input).includes("/api/generation-tasks/local-"))).toBe(false);
  expect(screen.queryByRole("alert")).toBeNull();

  resolveCreate(undefined);
  await act(async () => {
    await vi.runOnlyPendingTimersAsync();
  });
  vi.useRealTimers();
});

test("create page waits for asset uploads before generating with asset ids", async () => {
  let resolveUpload: (value: unknown) => void = () => undefined;
  const uploadPromise = new Promise((resolve) => {
    resolveUpload = resolve;
  });
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/assets/upload")) {
      await uploadPromise;
      return {
        ok: true,
        json: async () => ({
          id: "uploaded-asset-1",
          file_name: "sprite.png",
          file_type: "image/png",
          file_url: "/assets/uploads/sprite.png"
        })
      };
    }
    if (url.endsWith("/api/generation-tasks") && init?.method === "POST") {
      return { ok: true, json: async () => taskResponse() };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Asset Game" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a game using uploaded art" } });
  const file = new File(["png"], "sprite.png", { type: "image/png" });
  fireEvent.change(screen.getByLabelText("Assets"), { target: { files: [file] } });

  expect(screen.getByRole("button", { name: /generate/i })).toBeDisabled();
  expect(fetchMock.mock.calls.some(([input, init]) => String(input).endsWith("/api/generation-tasks") && init?.method === "POST")).toBe(false);

  await act(async () => {
    resolveUpload(undefined);
  });
  await waitFor(() => expect(screen.getByText("sprite.png")).toBeInTheDocument());
  expect(screen.getByRole("button", { name: /generate/i })).not.toBeDisabled();

  fireEvent.click(screen.getByRole("button", { name: /generate/i }));
  await waitFor(() => expect(screen.getAllByText("Draft saved").length).toBeGreaterThan(0));
  const createCall = fetchMock.mock.calls.find(([input, init]) => String(input).endsWith("/api/generation-tasks") && init?.method === "POST");
  expect(JSON.parse(String(createCall?.[1]?.body))).toMatchObject({ asset_ids: ["uploaded-asset-1"] });
});

test("create page requires title before generation", async () => {
  const fetchMock = vi.fn(async () => ({ ok: true, json: async () => ({ items: [] }) }));
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  expect(screen.getByRole("alert")).toHaveTextContent("Title is required.");
  expect(fetchMock).not.toHaveBeenCalledWith(
    "http://localhost:8000/api/generation-tasks",
    expect.objectContaining({ method: "POST" })
  );
});

test("create page loads generation history", async () => {
  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Task history")).toBeInTheDocument());
  expect(screen.getByText("older maze idea")).toBeInTheDocument();
  expect(screen.getByText("template-agent")).toBeInTheDocument();
});

test("create page lays out task history as full-width rows", async () => {
  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("older maze idea")).toBeInTheDocument());
  const historySection = screen.getByLabelText("Generation task history");
  const historyList = within(historySection).getByRole("list");
  const taskButton = within(historySection).getByRole("button", { name: /open task older maze idea/i });

  expect(historyList).toHaveClass("task-history-list");
  expect(taskButton).toHaveClass("task-history-card");
  expect(taskButton.closest("div")).toHaveClass("task-history-item");
});

test("create page scrolls to generation progress when opening a history task", async () => {
  const { scrolledElements, scrollIntoView } = mockScrollIntoView();

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("older maze idea")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /open task older maze idea/i }));

  await waitFor(() => expect(screen.getByText("Generation task")).toBeInTheDocument());
  await waitFor(() => {
    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "start" });
    expect(scrolledElements.some((element) => element.textContent?.includes("Generation task"))).toBe(true);
  });
});

test("create page scrolls to generation form when regenerating a draft game", async () => {
  const { scrolledElements, scrollIntoView } = mockScrollIntoView();
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({
          items: [gameResponse({ status: "draft", source_prompt: "original prompt", tags: ["Puzzle"] })]
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByRole("button", { name: /regenerate maze runner/i })).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /regenerate maze runner/i }));

  expect(screen.getByLabelText("Title")).toHaveValue("Maze Runner");
  expect(screen.getByLabelText("Prompt")).toHaveValue("original prompt");
  await waitFor(() => {
    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "start" });
    expect(scrolledElements.some((element) => element.classList.contains("create-form"))).toBe(true);
  });
});

test("create page deletes a generation history item", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks/task-history-1") && init?.method === "DELETE") {
      return { ok: true, status: 204, text: async () => "" };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({ id: "task-history-1", prompt: "older maze idea", result_game_id: "game-history-1" })
          ]
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("older maze idea")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /delete older maze idea/i }));

  await waitFor(() => expect(screen.queryByText("older maze idea")).not.toBeInTheDocument());
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/generation-tasks/task-history-1",
    expect.objectContaining({ method: "DELETE" })
  );
});

test("create page removes the generated game row when deleting task history", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks/task-history-1") && init?.method === "DELETE") {
      return { ok: true, status: 204, text: async () => "" };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({ id: "task-history-1", prompt: "older maze idea", result_game_id: "game-history-1" })
          ]
        })
      };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({ items: [gameResponse({ id: "game-history-1", title: "Maze Runner" })] })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Maze Runner")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /delete older maze idea/i }));

  await waitFor(() => expect(screen.queryByText("older maze idea")).not.toBeInTheDocument());
  expect(screen.queryByText("Maze Runner")).not.toBeInTheDocument();
});

test("create page can publish and unpublish generated games from published games", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/game-history-1/unpublish") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => gameResponse({ status: "draft", published_at: null })
      };
    }
    if (url.endsWith("/api/games/game-history-1/publish") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => gameResponse({ status: "published", published_at: "2026-06-19T10:00:00Z" })
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({
              id: "task-history-1",
              prompt: "older maze idea",
              result_game_id: "game-history-1",
              publication_status: "published"
            })
          ]
        })
      };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({ items: [gameResponse({ status: "published", published_at: "2026-06-19T10:00:00Z" })] })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Maze Runner")).toBeInTheDocument());
  const publishedGames = screen.getByLabelText("Published games");
  fireEvent.click(screen.getByRole("button", { name: /unpublish maze runner/i }));

  await waitFor(() => expect(within(publishedGames).getByText("Draft")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /publish maze runner/i }));

  await waitFor(() => expect(within(publishedGames).getByText("Published")).toBeInTheDocument());
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-history-1/unpublish",
    expect.objectContaining({ method: "POST" })
  );
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-history-1/publish",
    expect.objectContaining({ method: "POST" })
  );
});

test("create page uploads a selected cover when publishing a game", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/game-history-1/publish") && init?.method === "POST") {
      return {
        ok: true,
        json: async () => gameResponse({
          cover_url: "https://oss.example.com/gameweb-test/covers/game-history-1/cover.png",
          status: "published",
          published_at: "2026-06-19T10:00:00Z"
        })
      };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return { ok: true, json: async () => ({ items: [gameResponse()] }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Maze Runner")).toBeInTheDocument());
  const cover = new File(["cover-bytes"], "cover.png", { type: "image/png" });
  fireEvent.change(screen.getByLabelText("Cover for Maze Runner"), { target: { files: [cover] } });
  fireEvent.click(screen.getByRole("button", { name: /publish maze runner/i }));

  await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-history-1/publish",
    expect.objectContaining({ method: "POST", body: expect.any(FormData) })
  ));
  const publishCall = fetchMock.mock.calls.find(([input]) => String(input).endsWith("/api/games/game-history-1/publish"));
  const body = publishCall?.[1]?.body as FormData;
  expect(body.get("cover")).toBe(cover);
});

test("create page can regenerate a draft game by loading it into the create form", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            gameResponse({
              title: "Draft Maze",
              description: "Generated draft maze.",
              source_prompt: "make the original maze prompt",
              tags: ["Puzzle", "Arcade"],
              status: "draft"
            })
          ]
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Draft Maze")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /regenerate draft maze/i }));

  expect(screen.getByLabelText("Title")).toHaveValue("Draft Maze");
  expect(screen.getByLabelText("Prompt")).toHaveValue("make the original maze prompt");
  expect(screen.getByLabelText("Tags")).toHaveValue("Puzzle, Arcade");
});

test("create page falls back to description when a draft game has no source prompt", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks")) {
      return { ok: true, json: async () => ({ items: [] }) };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            gameResponse({
              title: "Legacy Draft",
              description: "Generated legacy description.",
              source_prompt: null,
              tags: ["Puzzle"],
              status: "draft"
            })
          ]
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Legacy Draft")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /regenerate legacy draft/i }));

  expect(screen.getByLabelText("Prompt")).toHaveValue("Generated legacy description.");
});

test("create page removes generated game controls after deleted task history", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/generation-tasks/task-history-1") && init?.method === "DELETE") {
      return { ok: true, status: 204, text: async () => "" };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({
              id: "task-history-1",
              prompt: "older maze idea",
              result_game_id: "game-history-1",
              publication_status: "published"
            })
          ]
        })
      };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({ items: [gameResponse({ status: "published", published_at: "2026-06-19T10:00:00Z" })] })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Published games")).toBeInTheDocument());
  expect(screen.getByText("Maze Runner")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /delete older maze idea/i }));
  await waitFor(() => expect(screen.queryByText("older maze idea")).not.toBeInTheDocument());
  expect(screen.queryByText("Maze Runner")).not.toBeInTheDocument();
});

test("create page can delete a generated game from publication control", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/game-history-1") && init?.method === "DELETE") {
      return { ok: true, status: 204, text: async () => "" };
    }
    if (url.endsWith("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => ({
          items: [
            taskResponse({
              id: "task-history-1",
              prompt: "older maze idea",
              result_game_id: "game-history-1",
              publication_status: "published"
            })
          ]
        })
      };
    }
    if (url.endsWith("/api/games/mine")) {
      return {
        ok: true,
        json: async () => ({ items: [gameResponse()] })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Maze Runner")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /delete maze runner/i }));

  await waitFor(() => expect(screen.queryByText("Maze Runner")).not.toBeInTheDocument());
  expect(screen.getByText("older maze idea")).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-history-1",
    expect.objectContaining({ method: "DELETE" })
  );
});

test("create page displays artifact storage metadata after generation", async () => {
  history.pushState({}, "", "/create");
  render(<App />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Meteor Dodge" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getByText("gameweb.bundle.v1")).toBeInTheDocument());
  expect(screen.getAllByText("local").length).toBeGreaterThan(0);
  expect(screen.getByText("gameweb-test")).toBeInTheDocument();
  expect(screen.getByText("Entrypoint object: games/task-1/index.html")).toBeInTheDocument();
  expect(screen.getAllByText("template-agent").length).toBeGreaterThan(0);
  expect(screen.getByText("v1")).toBeInTheDocument();
  expect(screen.getByText("420 tokens")).toBeInTheDocument();
  expect(screen.getByText("concept.png")).toBeInTheDocument();
});

test("create page blocks unauthenticated users", () => {
  localStorage.clear();
  history.pushState({}, "", "/create");
  render(<App />);
  expect(screen.getByRole("heading", { name: "Login" })).toBeInTheDocument();
});

test("create page clears an invalid session when history requests are unauthorized", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: false,
    status: 401,
    statusText: "Unauthorized",
    text: async () => JSON.stringify({ detail: "Invalid token" })
  })));

  history.pushState({}, "", "/create");
  render(<App />);

  await waitFor(() => expect(localStorage.getItem("access_token")).toBeNull());
  expect(screen.getAllByRole("alert").map((alert) => alert.textContent)).toContain("Login expired. Please log in again.");
});

test("create page can retry a failed generation task", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/generation-tasks/task-1/retry")) {
      return {
        ok: true,
        json: async () => taskResponse({
          id: "task-2",
          prompt: "make a dodger",
          status: "succeeded",
          status_message: "Draft saved",
          progress: 100,
          logs: "[\"Task queued\", \"Game bundle generated\", \"Draft saved\"]",
          result_game_id: "game-2",
          publication_status: "draft",
          error_message: null
        })
      };
    }
    if (url.includes("/api/generation-tasks")) {
      return {
        ok: true,
        json: async () => taskResponse({
          id: "task-1",
          prompt: "make a dodger",
          status: "failed",
          status_message: "Generation failed",
          progress: 40,
          logs: "[\"Task queued\", \"Generation failed\"]",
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
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Meteor Dodge" } });
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "make a dodger" } });
  fireEvent.click(screen.getByRole("button", { name: /generate/i }));

  await waitFor(() => expect(screen.getAllByText("Generation failed").length).toBeGreaterThan(0));
  fireEvent.click(screen.getByRole("button", { name: /retry generation/i }));

  await waitFor(() => expect(screen.getAllByText("Draft saved").length).toBeGreaterThan(0));
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/generation-tasks/task-1/retry",
    expect.objectContaining({ method: "POST" })
  );
});

test("create page shows backend asset upload errors", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/assets/upload")) {
      return { ok: false, text: async () => "Unsupported asset type" };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));

  history.pushState({}, "", "/create");
  render(<App />);

  const file = new File(["binary"], "script.exe", { type: "application/x-msdownload" });
  fireEvent.change(screen.getByLabelText("Assets"), { target: { files: [file] } });

  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Unsupported asset type"));
});
