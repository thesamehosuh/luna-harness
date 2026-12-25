import { Component, type ErrorInfo, type ReactNode } from "react";
import { RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/Button";

interface RouteErrorBoundaryProps {
  children: ReactNode;
  resetKey?: string;
}

interface RouteErrorBoundaryState {
  error: Error | null;
  prevResetKey?: string;
}

function isChunkLoadError(error: Error): boolean {
  const message = `${error.name} ${error.message}`.toLowerCase();
  return (
    message.includes("failed to fetch dynamically imported module") ||
    message.includes("importing a module script failed") ||
    message.includes("loading chunk") ||
    message.includes("chunkloaderror")
  );
}

export class RouteErrorBoundary extends Component<
  RouteErrorBoundaryProps,
  RouteErrorBoundaryState
> {
  state: RouteErrorBoundaryState = {
    error: null,
    prevResetKey: this.props.resetKey,
  };

  static getDerivedStateFromError(error: Error): Partial<RouteErrorBoundaryState> {
    return { error };
  }

  static getDerivedStateFromProps(
    props: RouteErrorBoundaryProps,
    state: RouteErrorBoundaryState,
  ): Partial<RouteErrorBoundaryState> | null {
    if (props.resetKey !== state.prevResetKey) {
      return { error: null, prevResetKey: props.resetKey };
    }
    return null;
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Dashboard route error:", error, info.componentStack);
  }

  private handleRetry = () => {
    this.setState({ error: null });
  };

  private handleReload = () => {
    window.location.reload();
  };

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;

    const staleAsset = isChunkLoadError(error);
    return (
      <div
        role="alert"
        className="mx-auto my-10 max-w-lg rounded-panel border border-border bg-card p-6 text-card-foreground"
      >
        <h2 className="font-display text-lg font-semibold leading-snug">
          {staleAsset ? "Dashboard updated" : "Could not load this page"}
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
          {staleAsset
            ? "This tab is running an older dashboard build. Reload to load the latest page."
            : error.message || "An unexpected error occurred while rendering this view"}
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-2">
          <Button size="sm" onClick={this.handleReload}>
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Reload page</span>
          </Button>
          {!staleAsset && (
            <Button outlined size="sm" onClick={this.handleRetry}>
              <span>Try again</span>
            </Button>
          )}
        </div>
      </div>
    );
  }
}
