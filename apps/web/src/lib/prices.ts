import type { PriceBar } from "@/lib/api";

/** Latest close and its % change vs the previous bar (bars are already split-adjusted). */
export function latestMove(bars: PriceBar[]): { date: string; close: number; changePct: number | null } | null {
  const last = bars.at(-1);
  if (!last) return null;
  const prev = bars.at(-2);
  const changePct = prev && prev.close > 0 ? ((last.close - prev.close) / prev.close) * 100 : null;
  return { date: last.date, close: last.close, changePct };
}

export const formatPrice = (n: number) =>
  n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const formatVolume = (n: number) =>
  Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(n);
