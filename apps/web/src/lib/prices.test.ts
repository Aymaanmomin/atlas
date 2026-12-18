import { describe, expect, it } from "vitest";

import { formatPrice, formatVolume, latestMove } from "@/lib/prices";

const bar = (date: string, close: number) => ({ date, open: close, high: close, low: close, close, volume: 1 });

describe("latestMove", () => {
  it("returns the last close and change vs the previous bar", () => {
    const m = latestMove([bar("2026-12-14", 200), bar("2026-12-15", 210)]);
    expect(m).toMatchObject({ date: "2026-12-15", close: 210 });
    expect(m?.changePct).toBeCloseTo(5);
  });

  it("handles one bar and no bars", () => {
    expect(latestMove([bar("2026-12-15", 10)])?.changePct).toBeNull();
    expect(latestMove([])).toBeNull();
  });
});

describe("number formats", () => {
  it("formats prices with 2 decimals and volume compactly", () => {
    expect(formatPrice(4943.9)).toBe("4,943.90");
    expect(formatVolume(304_348_375)).toBe("304.3M");
  });
});
