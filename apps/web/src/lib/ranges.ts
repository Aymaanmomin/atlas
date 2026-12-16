import type { PriceBar } from "@/lib/api";

export const RANGES = ["1M", "6M", "1Y", "2Y"] as const;
export type Range = (typeof RANGES)[number];

const RANGE_DAYS: Record<Range, number> = { "1M": 31, "6M": 183, "1Y": 366, "2Y": 731 };

/** Bars after (asOf - range). Matches the API's range semantics. Dates are ISO yyyy-mm-dd strings. */
export function sliceRange(bars: PriceBar[], range: Range, asOf: string | null): PriceBar[] {
  if (!asOf) return [];
  const start = new Date(`${asOf}T00:00:00Z`);
  start.setUTCDate(start.getUTCDate() - RANGE_DAYS[range]);
  const cutoff = start.toISOString().slice(0, 10);
  return bars.filter((b) => b.date > cutoff);
}
