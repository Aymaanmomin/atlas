/** "Dec 15, 2026" for an ISO date, formatted in UTC so the calendar day never shifts. */
export function formatTradeDate(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function asOfLabel(asOf: string | null): string {
  return asOf ? `End-of-day data as of ${formatTradeDate(asOf)}` : "No price data yet";
}

export const formatCik = (cik: number) => cik.toString().padStart(10, "0");

export type ChangeTone = "gain" | "loss" | "flat" | "none";

/**
 * Daily % change for display. Direction is carried by ▲/▼ and a word for screen readers,
 * never by color alone. Null (fewer than two bars) shows "—".
 */
export function formatChange(pct: number | null | undefined): {
  arrow: string;
  value: string;
  tone: ChangeTone;
  spoken: string;
} {
  if (pct === null || pct === undefined || Number.isNaN(pct)) {
    return { arrow: "", value: "—", tone: "none", spoken: "no change data" };
  }
  const value = `${Math.abs(pct).toFixed(2)}%`;
  if (value === "0.00%") return { arrow: "", value, tone: "flat", spoken: "unchanged" };
  return pct > 0
    ? { arrow: "▲", value, tone: "gain", spoken: `up ${value}` }
    : { arrow: "▼", value, tone: "loss", spoken: `down ${value}` };
}
