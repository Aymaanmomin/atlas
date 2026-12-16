import { Badge } from "@/components/ui/badge";
import type { ApiHealth } from "@/lib/api";

/** Presentational: renders "API: ok" / "API: unreachable" for a health result. */
export function ApiStatusBadge({ health }: { health: ApiHealth }) {
  if (health.state === "ok") {
    return (
      <Badge variant="secondary" title={`version ${health.version}`}>
        <span aria-hidden className="size-2 rounded-full bg-emerald-500" />
        API: ok
      </Badge>
    );
  }
  return (
    <Badge variant="destructive" title={health.reason}>
      API: unreachable
    </Badge>
  );
}
