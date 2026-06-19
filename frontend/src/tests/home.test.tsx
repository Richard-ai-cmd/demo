import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

function gameResponse(overrides = {}) {
  return {
    id: "game-1",
    title: "Star Clicker",
    description: "Click stars.",
    author_id: "author-1",
    author_name: "Demo",
    cover_url: "/cover.svg",
    play_url: "/assets/games/game-1/index.html",
    tags: ["Arcade", "Clicker"],
    status: "published",
    play_count: 3,
    published_at: "2026-06-18T09:30:00Z",
    like_count: 2,
    favorite_count: 4,
    liked: false,
    favorited: false,
    ...overrides
  };
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/tags")) {
      return { ok: true, json: async () => ({ items: ["Arcade", "Puzzle", "Clicker"] }) };
    }
    if (url.endsWith("/api/games/game-1/favorite") && init?.method === "POST") {
      return { ok: true, json: async () => ({ favorited: true }) };
    }
    return {
      ok: true,
      json: async () => ({ items: [gameResponse()] })
    };
  }));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("home renders games returned by the api", async () => {
  render(<App />);
  await waitFor(() => expect(screen.getByText("Star Clicker")).toBeInTheDocument());
  expect(screen.getByText("By Demo")).toBeInTheDocument();
  expect(screen.getByText("Click stars.")).toBeInTheDocument();
  expect(screen.getAllByText("Arcade").length).toBeGreaterThan(0);
  expect(screen.getAllByText("Clicker").length).toBeGreaterThan(0);
  expect(screen.getByText(/Published/)).toHaveTextContent("Published");
});

test("home keeps the full tag filter list independent from filtered games", async () => {
  render(<App />);

  await waitFor(() => expect(screen.getByRole("button", { name: "Puzzle" })).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: "Arcade" }));

  await waitFor(() => expect(fetch).toHaveBeenCalledWith("http://localhost:8000/api/games?tag=Arcade", expect.anything()));
  expect(screen.getByRole("button", { name: "Puzzle" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Clicker" })).toBeInTheDocument();
});

test("home can favorite a game from the catalog card", async () => {
  localStorage.setItem("access_token", "token");
  const fetchMock = fetch as unknown as ReturnType<typeof vi.fn>;

  render(<App />);

  await waitFor(() => expect(screen.getByRole("button", { name: /save star clicker/i })).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /save star clicker/i }));

  await waitFor(() => expect(screen.getByRole("button", { name: /saved star clicker/i })).toBeInTheDocument());
  expect(screen.getByText("5 saves")).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-1/favorite",
    expect.objectContaining({ method: "POST" })
  );
});

test("home clears an invalid session when favorite is unauthorized", async () => {
  localStorage.setItem("access_token", "token");
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/tags")) {
      return { ok: true, json: async () => ({ items: ["Arcade"] }) };
    }
    if (url.endsWith("/api/games/game-1/favorite") && init?.method === "POST") {
      return {
        ok: false,
        status: 401,
        statusText: "Unauthorized",
        text: async () => JSON.stringify({ detail: "Not authenticated" })
      };
    }
    return {
      ok: true,
      json: async () => ({ items: [gameResponse()] })
    };
  }));

  render(<App />);

  await waitFor(() => expect(screen.getByRole("button", { name: /save star clicker/i })).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /save star clicker/i }));

  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Login expired. Please log in again."));
  expect(localStorage.getItem("access_token")).toBeNull();
});

test("home shows an error when the games api fails", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: false,
    text: async () => "Catalog unavailable"
  })));

  render(<App />);

  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Catalog unavailable"));
});
