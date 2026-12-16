import { Suspense } from "react";

import Link from "next/link";

import { ApiStatus } from "@/components/api-status";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-semibold tracking-tight">Atlas</h1>
        <p className="text-muted-foreground">
          Financial intelligence for the S&amp;P 500: filings, insiders, institutions and government
          contracts on one timeline.
        </p>
        <p className="text-sm text-muted-foreground">
          Search above, or jump to{" "}
          {["NVDA", "AAPL", "BRK.B", "GOOGL"].map((t, i) => (
            <span key={t}>
              {i > 0 && ", "}
              <Link href={`/company/${t}`} className="font-mono underline underline-offset-2">
                {t}
              </Link>
            </span>
          ))}
          .
        </p>
      </header>
      <Card>
        <CardHeader>
          <CardTitle>System status</CardTitle>
          <CardDescription>Live check against the Atlas API.</CardDescription>
        </CardHeader>
        <CardContent>
          <Suspense fallback={<Badge variant="outline">API: checking…</Badge>}>
            <ApiStatus />
          </Suspense>
        </CardContent>
      </Card>
    </main>
  );
}
