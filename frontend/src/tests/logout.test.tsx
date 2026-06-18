import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { Layout } from "../components/Layout";

test("logout clears token and calls backend logout", () => {
  localStorage.setItem("access_token", "token");
  const fetchMock = vi.fn(async () => ({ ok: true, json: async () => ({ message: "logged out" }) }));
  vi.stubGlobal("fetch", fetchMock);

  render(<MemoryRouter><Layout><main>Content</main></Layout></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: /logout/i }));

  expect(localStorage.getItem("access_token")).toBeNull();
  expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/api/auth/logout", expect.objectContaining({ method: "POST" }));
  vi.unstubAllGlobals();
});
