import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { PriceChart } from "@/components/price-chart";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { getCompany, getPrices } from "@/lib/api-cached";
import { formatCik } from "@/lib/format";

/** Tabs filled in by later milestones. Empty states say when, so nothing looks broken. */
const UPCOMING_TABS = [
  { value: "financials", label: "Financials", note: "Fundamentals from SEC XBRL filings (M3)." },
  { value: "earnings", label: "Earnings", note: "Quarter-over-quarter results (M3)." },
  { value: "insiders", label: "Insiders", note: "Form 4 insider transactions (M4)." },
  { value: "ownership", label: "Ownership", note: "13F institutional holdings (M5)." },
  { value: "government", label: "Government", note: "Federal contracts (M6)." },
  { value: "news", label: "News", note: "8-K corporate events (M7)." },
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
        <p className="text-sm text-muted-foreground">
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
        <TabsList className="flex-wrap">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          {UPCOMING_TABS.map((t) => (
            <TabsTrigger key={t.value} value={t.value}>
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
                Coming soon: {t.note}
              </CardContent>
            </Card>
          </TabsContent>
        ))}
      </Tabs>
    </>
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
