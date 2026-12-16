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
