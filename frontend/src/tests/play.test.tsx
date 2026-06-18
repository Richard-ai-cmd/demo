import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/games/game-1/play")) {
      return { ok: true, json: async () => ({ play_count: 8 }) };
    }
    if (url.includes("/api/games/game-1")) {
      return {
        ok: true,
        json: async () => ({
          id: "game-1",
          title: "Meteor Dodge",
          description: "Dodge meteors.",
          author_name: "Demo",
          cover_url: "/cover.svg",
          play_url: "/assets/games/game-1/index.html",
          manifest_url: "/assets/games/game-1/metadata.json",
          tags: ["Action"],
          play_count: 7,
          published_at: "2026-06-18T09:30:00Z",
          like_count: 0,
          favorite_count: 0,
          liked: false,
          favorited: false
        })
      };
    }
    return { ok: true, json: async () => ({ items: [] }) };
  }));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("play page can restart the iframe without changing the play url", async () => {
  history.pushState({}, "", "/play/game-1");
  render(<App />);

  const frame = await screen.findByTitle("Meteor Dodge");
  expect(frame).toHaveAttribute("src", "/assets/games/game-1/index.html");

  fireEvent.click(screen.getByRole("button", { name: /restart/i }));
  expect(screen.getByTitle("Meteor Dodge")).toHaveAttribute("src", "/assets/games/game-1/index.html");
});

test("play page shows iframe load failures", async () => {
  history.pushState({}, "", "/play/game-1");
  render(<App />);

  const frame = await screen.findByTitle("Meteor Dodge");
  fireEvent.error(frame);

  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Game failed to load."));
});
