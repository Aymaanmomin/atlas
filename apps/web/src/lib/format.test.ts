import { describe, expect, it } from "vitest";

import { asOfLabel, formatChange, formatCik, formatTradeDate } from "@/lib/format";

describe("format", () => {
  it("formats trade dates without timezone drift", () => {
    expect(formatTradeDate("2026-12-15")).toBe("Dec 15, 2026");
    expect(formatTradeDate("2026-01-01")).toBe("Jan 1, 2026");
  });

  it("labels end-of-day data", () => {
    expect(asOfLabel("2026-12-15")).toBe("End-of-day data as of Dec 15, 2026");
    expect(asOfLabel(null)).toBe("No price data yet");
  });

  it("pads CIKs to 10 digits", () => {
    expect(formatCik(320193)).toBe("0000320193");
  });
});

describe("formatChange", () => {
  it("pairs gains and losses with arrows", () => {
    expect(formatChange(1.234)).toEqual({ arrow: "▲", value: "1.23%", tone: "gain", spoken: "up 1.23%" });
    expect(formatChange(-0.456)).toEqual({ arrow: "▼", value: "0.46%", tone: "loss", spoken: "down 0.46%" });
  });

  it("treats zero (after rounding) as flat and null as unknown", () => {
    expect(formatChange(0.001).tone).toBe("flat");
    expect(formatChange(null)).toMatchObject({ value: "—", tone: "none" });
  });
});
