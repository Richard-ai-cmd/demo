import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("detail page shows an error when the game api fails", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: false,
    text: async () => "Game not found"
  })));

  history.pushState({}, "", "/games/missing-game");
  render(<App />);

  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Game not found"));
});

function gameResponse(overrides = {}) {
  return {
    id: "game-1",
    title: "Meteor Dodge",
    description: "Dodge meteors.",
    author_id: "author-1",
    author_name: "Creator",
    cover_url: "/cover.svg",
    play_url: "https://oss.example.com/gameweb/games/game-1/index.html",
    manifest_url: "https://oss.example.com/gameweb/games/game-1/metadata.json",
    tags: ["Action"],
    status: "published",
    play_count: 7,
    published_at: "2026-06-18T09:30:00Z",
    like_count: 0,
    favorite_count: 0,
    liked: false,
    favorited: false,
    is_owner: true,
    ...overrides
  };
}

test("detail page lets the author unpublish and publish a game", async () => {
  localStorage.setItem("access_token", "token");
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.endsWith("/api/games/game-1/unpublish") && init?.method === "POST") {
      return { ok: true, json: async () => gameResponse({ status: "draft", published_at: null }) };
    }
    if (url.endsWith("/api/games/game-1/publish") && init?.method === "POST") {
      return { ok: true, json: async () => gameResponse({ status: "published", published_at: "2026-06-19T10:00:00Z" }) };
    }
    if (url.endsWith("/api/games/game-1")) {
      return { ok: true, json: async () => gameResponse() };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  });
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/games/game-1");
  render(<App />);

  await waitFor(() => expect(screen.getByText("Status: published")).toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: /unpublish/i }));

  await waitFor(() => expect(screen.getByText("Status: draft")).toBeInTheDocument());
  expect(screen.getByRole("button", { name: /publish/i })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /^publish$/i }));

  await waitFor(() => expect(screen.getByText("Status: published")).toBeInTheDocument());
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-1/unpublish",
    expect.objectContaining({ method: "POST" })
  );
  expect(fetchMock).toHaveBeenCalledWith(
    "http://localhost:8000/api/games/game-1/publish",
    expect.objectContaining({ method: "POST" })
  );
});
