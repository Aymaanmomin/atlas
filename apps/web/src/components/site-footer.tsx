import { Suspense } from "react";

import { ApiStatus } from "@/components/api-status";

export function SiteFooter() {
  return (
    <footer className="border-t border-border">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-6 py-4 text-xs text-muted-foreground">
        <p className="text-pretty">
          End-of-day market data, not real-time. A non-commercial portfolio
          project; not investment advice.
        </p>
        <Suspense fallback={<span>API: checking…</span>}>
          <ApiStatus />
        </Suspense>
      </div>
    </footer>
  );
}
