import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { App } from "../App";

afterEach(() => {
  vi.unstubAllGlobals();
});

test("login page validates required fields before calling the api", () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/login");
  render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "Login" }));

  expect(screen.getByRole("alert")).toHaveTextContent("Email and password are required.");
  expect(fetchMock).not.toHaveBeenCalled();
});

test("register page validates required fields before calling the api", () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);

  history.pushState({}, "", "/register");
  render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "Register" }));

  expect(screen.getByRole("alert")).toHaveTextContent("Email, display name, and password are required.");
  expect(fetchMock).not.toHaveBeenCalled();
});
