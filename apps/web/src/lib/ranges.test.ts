import { describe, expect, it } from "vitest";

import type { PriceBar } from "@/lib/api";
import { sliceRange } from "@/lib/ranges";

const bar = (date: string): PriceBar => ({ date, open: 1, high: 1, low: 1, close: 1, volume: 1 });
const BARS = ["2024-12-16", "2025-12-15", "2025-12-16", "2026-06-15", "2026-11-14", "2026-11-15", "2026-12-15"].map(bar);

describe("sliceRange", () => {
  it("keeps bars after asOf minus the range, like the API", () => {
    const dates = (r: "1M" | "6M" | "1Y" | "2Y") => sliceRange(BARS, r, "2026-12-15").map((b) => b.date);
    expect(dates("1M")).toEqual(["2026-11-15", "2026-12-15"]); // cutoff 2026-11-14 is excluded
    // 6M cutoff = 2026-06-15 (183 days), excluded like every cutoff.
    expect(dates("6M")).toEqual(["2026-11-14", "2026-11-15", "2026-12-15"]);
    expect(dates("1Y")[0]).toBe("2025-12-15"); // cutoff = 2025-12-14 (366 days)
    expect(dates("2Y")).toHaveLength(BARS.length);
  });

  it("returns nothing without an as-of date", () => {
    expect(sliceRange(BARS, "1Y", null)).toEqual([]);
  });
});
