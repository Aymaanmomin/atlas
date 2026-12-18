import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";

import { SearchBox } from "@/components/search-box";
import type { SearchResult } from "@/lib/api";
import { getQuote } from "@/lib/api-cached";
import { formatChange, formatTradeDate } from "@/lib/format";
import { formatPrice } from "@/lib/prices";
import { cn } from "@/lib/utils";

const POPULAR = ["NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META"] as const;

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center gap-10 px-6 pt-24 pb-16 sm:pt-32">
      <header className="flex flex-col items-center gap-3 text-center">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
          Atlas
        </h1>
        <p className="max-w-xl text-pretty text-muted-foreground">
          Financial intelligence for the S&amp;P 500: prices today; filings,
          insiders, institutions and government contracts next, on one timeline.
        </p>
      </header>

      <SearchBox size="lg" autoFocus />

      <section aria-labelledby="popular" className="flex w-full flex-col gap-3">
        <h2 id="popular" className="text-sm font-medium text-muted-foreground">
          Popular
        </h2>
        <Suspense
          fallback={
            <PopularGrid
              quotes={POPULAR.map((t) => ({ ticker: t, quote: null }))}
            />
          }
        >
          <Popular />
        </Suspense>
      </section>
    </main>
  );
}

async function Popular() {
  await connection(); // fetch at request time (cached for an hour), never at build time
  const quotes = await Promise.all(
    POPULAR.map(async (t) => ({ ticker: t, quote: await getQuote(t) })),
  );
  return <PopularGrid quotes={quotes} />;
}

function PopularGrid({
  quotes,
}: {
  quotes: { ticker: string; quote: SearchResult | null }[];
}) {
  const asOf = quotes.map((q) => q.quote?.last_date).find(Boolean);
  return (
    <>
      <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {quotes.map(({ ticker, quote }) => (
          <li key={ticker}>
            <QuoteLink ticker={ticker} quote={quote} />
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">
        {asOf
          ? `Closes as of ${formatTradeDate(asOf)} · end-of-day, not real-time`
          : " "}
      </p>
    </>
  );
}

function QuoteLink({
  ticker,
  quote,
}: {
  ticker: string;
  quote: SearchResult | null;
}) {
  const c = formatChange(quote?.change_pct);
  return (
    <Link
      href={`/company/${ticker}`}
      className="flex flex-col gap-1 rounded-lg border border-border bg-card px-3 py-2.5 transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2"
    >
      <span className="flex items-baseline justify-between gap-2">
        <span className="font-mono text-sm font-medium">{ticker}</span>
        <span className="text-sm tabular-nums">
          {quote?.last_close != null ? formatPrice(quote.last_close) : "—"}
        </span>
      </span>
      <span className="flex items-baseline justify-between gap-2 text-xs">
        <span className="min-w-0 truncate text-muted-foreground">
          {quote?.name ?? " "}
        </span>
        <span
          className={cn(
            "shrink-0 font-medium tabular-nums",
            c.tone === "gain" && "text-gain",
            c.tone === "loss" && "text-loss",
            (c.tone === "flat" || c.tone === "none") && "text-muted-foreground",
          )}
        >
          <span aria-hidden>
            {c.arrow && `${c.arrow} `}
            {c.value}
          </span>
          <span className="sr-only">{c.spoken}</span>
        </span>
      </span>
    </Link>
  );
}
