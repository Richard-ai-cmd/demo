import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

function savedGameResponse(overrides = {}) {
  return {
    id: "game-1",
    title: "Saved Star",
    description: "A saved arcade game.",
    source_prompt: null,
    author_id: "author-1",
    author_name: "Demo",
    cover_url: "/cover.svg",
    play_url: "/assets/games/game-1/index.html",
    tags: ["Arcade"],
    status: "published",
    play_count: 3,
    published_at: "2026-06-18T09:30:00Z",
    like_count: 2,
    favorite_count: 1,
    liked: false,
    favorited: true,
    ...overrides
  };
}

beforeEach(() => {
  localStorage.setItem("access_token", "token");
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/favorites")) {
      return { ok: true, json: async () => ({ items: [savedGameResponse()] }) };
    }
    if (url.endsWith("/api/games/game-1/favorite") && init?.method === "POST") {
      return { ok: true, json: async () => ({ favorited: false }) };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));
});

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("saved page lists favorite games and removes a game when it is unsaved", async () => {
  render(<App />);

  fireEvent.click(screen.getByRole("link", { name: /saved/i }));

  await waitFor(() => expect(screen.getByText("Saved Star")).toBeInTheDocument());
  expect(screen.getByText("A saved arcade game.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /saved saved star/i }));

  await waitFor(() => expect(screen.queryByText("Saved Star")).not.toBeInTheDocument());
  expect(screen.getByText("No saved games yet.")).toBeInTheDocument();
  expect(fetch).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/favorites",
    expect.anything()
  );
});
