import { cacheLife } from "next/cache";

import { companyPath, fetchJson, pricesPath, type CompanyDetail, type PriceSeries } from "@/lib/api";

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
