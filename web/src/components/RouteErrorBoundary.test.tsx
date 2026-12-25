// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RouteErrorBoundary } from "./RouteErrorBoundary";

afterEach(cleanup);

function Boom({ message }: { message: string }): never {
  throw new Error(message);
}

describe("RouteErrorBoundary", () => {
  it("shows a stale-build reload prompt for dynamic chunk load failures", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      render(
        <RouteErrorBoundary resetKey="/behaviour">
          <Boom message="Failed to fetch dynamically imported module: http://localhost:9119/assets/BehaviourPage-abc.js" />
        </RouteErrorBoundary>,
      );

      expect(screen.getByRole("alert").textContent).toContain("Dashboard updated");
      expect(screen.getByRole("button", { name: "Reload page" })).toBeTruthy();
    } finally {
      spy.mockRestore();
    }
  });

  it("resets cleanly when navigating to a new route", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      const { rerender } = render(
        <RouteErrorBoundary resetKey="/behaviour">
          <Boom message="Unexpected render crash" />
        </RouteErrorBoundary>,
      );

      expect(screen.getByRole("alert").textContent).toContain("Could not load this page");

      rerender(
        <RouteErrorBoundary resetKey="/character">
          <div>Recovered view</div>
        </RouteErrorBoundary>,
      );

      expect(screen.getByText("Recovered view")).toBeTruthy();
    } finally {
      spy.mockRestore();
    }
  });
});
