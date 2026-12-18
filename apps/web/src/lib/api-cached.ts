import { cacheLife } from "next/cache";

import {
  companyPath,
  fetchJson,
  pricesPath,
  searchPath,
  type CompanyDetail,
  type PriceSeries,
  type SearchResult,
} from "@/lib/api";

// End-of-day data changes once a night, so server renders reuse API responses for an hour.

export async function getCompany(ticker: string): Promise<CompanyDetail | null> {
  "use cache";
  cacheLife("hours");
  return fetchJson<CompanyDetail>(companyPath(ticker));
}

/** Always the full 2-year series; range buttons slice it in the browser without refetching. */
export async function getPrices(ticker: string): Promise<PriceSeries | null> {
  "use cache";
  cacheLife("hours");
  return fetchJson<PriceSeries>(pricesPath(ticker));
}

/**
 * Latest close and daily change for one ticker, via the search endpoint (exact ticker ranks first).
 * Null if the ticker isn't found or the API is down: the home page still renders its links.
 */
export async function getQuote(ticker: string): Promise<SearchResult | null> {
  "use cache";
  cacheLife("hours");
  try {
    const results = await fetchJson<SearchResult[]>(searchPath(ticker, 1));
    return results?.find((r) => r.ticker === ticker) ?? null;
  } catch {
    return null;
  }
}
