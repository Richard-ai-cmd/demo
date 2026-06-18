import { render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: true,
    json: async () => ({
      items: [{
        id: "game-1",
        title: "Star Clicker",
        description: "Click stars.",
        author_name: "Demo",
        cover_url: "/cover.svg",
        play_url: "/assets/games/game-1/index.html",
        tags: ["Arcade"],
        play_count: 3,
        published_at: "2026-06-18T09:30:00Z"
      }]
    })
  })));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("home renders games returned by the api", async () => {
  render(<App />);
  await waitFor(() => expect(screen.getByText("Star Clicker")).toBeInTheDocument());
  expect(screen.getAllByText("Arcade").length).toBeGreaterThan(0);
  expect(screen.getByText(/Published/)).toHaveTextContent("Published");
});
