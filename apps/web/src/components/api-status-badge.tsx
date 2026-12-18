import type { ApiHealth } from "@/lib/api";
import { cn } from "@/lib/utils";

/** Small footer indicator: a status dot (shape-independent text too) plus "API: ok" / "API: unreachable". */
export function ApiStatusBadge({ health }: { health: ApiHealth }) {
  const ok = health.state === "ok";
  return (
    <span
      className="inline-flex items-center gap-1.5"
      title={ok ? `version ${health.version}` : health.reason}
    >
      <span
        aria-hidden
        className={cn("size-1.5 rounded-full", ok ? "bg-gain" : "bg-loss")}
      />
      {ok ? "API: ok" : "API: unreachable"}
    </span>
  );
}
