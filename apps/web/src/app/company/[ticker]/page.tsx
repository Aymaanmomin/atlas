import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { PriceChart } from "@/components/price-chart";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { getCompany, getPrices } from "@/lib/api-cached";
import { formatChange, formatCik, formatTradeDate } from "@/lib/format";
import { formatPrice, latestMove } from "@/lib/prices";
import { cn } from "@/lib/utils";

/** Tabs filled in by later milestones. Empty states say what's coming, so nothing looks broken. */
const UPCOMING_TABS = [
  { value: "financials", label: "Financials", note: "Fundamentals from SEC XBRL filings." },
  { value: "earnings", label: "Earnings", note: "Quarter-over-quarter results from SEC filings." },
  { value: "insiders", label: "Insiders", note: "Form 4 insider transactions, with filing delays shown." },
  { value: "ownership", label: "Ownership", note: "13F institutional holdings, by quarter-end and filing date." },
  { value: "government", label: "Government", note: "Federal contract awards from USAspending." },
  { value: "news", label: "News", note: "8-K corporate events from SEC filings." },
] as const;

export default function CompanyPage({ params }: PageProps<"/company/[ticker]">) {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-8">
      <Suspense fallback={<CompanySkeleton />}>
        <CompanyView params={params} />
      </Suspense>
    </main>
  );
}

async function CompanyView({ params }: { params: Promise<{ ticker: string }> }) {
  const { ticker } = await params;
  const symbol = decodeURIComponent(ticker).toUpperCase();
  const [company, prices] = await Promise.all([getCompany(symbol), getPrices(symbol)]);
  if (!company) notFound();

  const otherClasses = company.tickers.filter((t) => t !== company.ticker);
  const move = latestMove(prices?.bars ?? []);
  return (
    <>
      <header className="flex flex-col gap-2">
        <div className="flex flex-wrap items-baseline gap-3">
          <h1 className="text-3xl font-semibold tracking-tight">{company.name}</h1>
          <Badge variant="secondary" className="font-mono">
            {company.ticker}
          </Badge>
          {!company.in_sp500 && <Badge variant="outline">Not in S&amp;P 500</Badge>}
        </div>
        {move && <PriceHeadline {...move} />}
        <p className="text-sm text-pretty text-muted-foreground">
          {[company.sector, company.industry].filter(Boolean).join(" · ")}
          <span className="mx-2">·</span>
          <span title="SEC Central Index Key">CIK {formatCik(company.cik)}</span>
          {otherClasses.length > 0 && (
            <>
              <span className="mx-2">·</span>
              Also listed as{" "}
              {otherClasses.map((t, i) => (
                <span key={t}>
                  {i > 0 && ", "}
                  <Link href={`/company/${t}`} className="font-mono underline underline-offset-2">
                    {t}
                  </Link>
                </span>
              ))}
            </>
          )}
        </p>
      </header>

      <Tabs defaultValue="overview">
        <TabsList className="max-w-full justify-start overflow-x-auto">
          <TabsTrigger value="overview" className={TAB_ACTIVE}>
            Overview
          </TabsTrigger>
          {UPCOMING_TABS.map((t) => (
            <TabsTrigger key={t.value} value={t.value} className={TAB_ACTIVE}>
              {t.label}
            </TabsTrigger>
          ))}
        </TabsList>
        <TabsContent value="overview">
          <Card>
            <CardContent>
              <PriceChart bars={prices?.bars ?? []} asOf={prices?.as_of ?? null} />
            </CardContent>
          </Card>
        </TabsContent>
        {UPCOMING_TABS.map((t) => (
          <TabsContent key={t.value} value={t.value}>
            <Card>
              <CardContent className="py-10 text-center text-sm text-muted-foreground">
                <span className="font-medium text-foreground">Planned.</span> {t.note}
              </CardContent>
            </Card>
          </TabsContent>
        ))}
      </Tabs>
    </>
  );
}

const TAB_ACTIVE = "data-active:ring-1 data-active:ring-inset data-active:ring-brand/70"; // see SELECTED

function PriceHeadline({ date, close, changePct }: { date: string; close: number; changePct: number | null }) {
  const c = formatChange(changePct);
  return (
    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
      <span className="text-3xl font-semibold tracking-tight tabular-nums">${formatPrice(close)}</span>
      <span
        className={cn(
          "text-base font-medium tabular-nums",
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
      <span className="text-sm text-muted-foreground">
        Close, {formatTradeDate(date)} · end-of-day, not real-time
      </span>
    </div>
  );
}

function CompanySkeleton() {
  return (
    <div className="flex animate-pulse flex-col gap-4" aria-busy="true" aria-label="Loading company">
      <div className="h-9 w-72 rounded-md bg-muted" />
      <div className="h-4 w-96 rounded-md bg-muted" />
      <div className="h-[480px] rounded-xl bg-muted/50" />
    </div>
  );
}
