// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RouteErrorBoundary } from "./RouteErrorBoundary";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLDivElement | null = null;
let root: Root | null = null;

afterEach(() => {
  if (root) {
    act(() => root!.unmount());
    root = null;
  }
  host?.remove();
  host = null;
});

function Boom({ message }: { message: string }): never {
  throw new Error(message);
}

describe("RouteErrorBoundary", () => {
  it("shows a stale-build reload prompt for dynamic chunk load failures", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      host = document.createElement("div");
      document.body.append(host);
      root = createRoot(host);
      act(() => {
        root!.render(
          <RouteErrorBoundary resetKey="/behaviour">
            <Boom message="Failed to fetch dynamically imported module: http://localhost:9119/assets/BehaviourPage-abc.js" />
          </RouteErrorBoundary>,
        );
      });

      const alert = host.querySelector('[role="alert"]');
      expect(alert?.textContent).toContain("Dashboard updated");
      expect(host.querySelector("button")?.textContent).toContain("Reload page");
    } finally {
      spy.mockRestore();
    }
  });

  it("resets cleanly when navigating to a new route", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      host = document.createElement("div");
      document.body.append(host);
      root = createRoot(host);
      act(() => {
        root!.render(
          <RouteErrorBoundary resetKey="/behaviour">
            <Boom message="Unexpected render crash" />
          </RouteErrorBoundary>,
        );
      });

      expect(host.querySelector('[role="alert"]')?.textContent).toContain("Could not load this page");

      act(() => {
        root!.render(
          <RouteErrorBoundary resetKey="/character">
            <div>Recovered view</div>
          </RouteErrorBoundary>,
        );
      });

      expect(host.textContent).toContain("Recovered view");
    } finally {
      spy.mockRestore();
    }
  });
});
