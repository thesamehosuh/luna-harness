import type { StatusResponse } from "@/lib/api";
import type { Translations } from "@/i18n/types";
import { en } from "@/i18n/en";

export function gatewayLine(
  status: StatusResponse,
  t: Translations,
): { label: string; tone: string } {
  const g = t.app.gatewayStrip;
  const byState: Record<string, { label: string; tone: string }> = {
    running: { label: g.running, tone: "text-success" },
    starting: { label: g.starting, tone: "text-warning" },
    startup_failed: { label: g.failed, tone: "text-destructive" },
    // Live: some channels offline. Retained on a dead PID: a watchdog hard-exited a wedged
    // process (gateway_exit_reason names it) — same verdict `hermes gateway status` prints.
    degraded: {
      label: g.degraded ?? en.app.gatewayStrip.degraded!,
      tone: status.gateway_running ? "text-warning" : "text-destructive",
    },
    stopped: { label: g.stopped, tone: "text-muted-foreground" },
  };
  // Alive but housekeeping stopped stamping the heartbeat: 'Running' would be the lie the
  // reporter saw (loop/housekeeping wedged while gateway_state.json still said running).
  if (status.gateway_heartbeat_stale_s != null) {
    return {
      label: g.heartbeatStale ?? en.app.gatewayStrip.heartbeatStale!,
      tone: "text-destructive",
    };
  }
  if (status.gateway_state && byState[status.gateway_state]) {
    return byState[status.gateway_state];
  }
  return status.gateway_running
    ? { label: g.running, tone: "text-success" }
    : { label: g.off, tone: "text-muted-foreground" };
}
