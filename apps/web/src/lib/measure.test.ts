import { describe, expect, it } from "vitest";

import type { PriceBar } from "@/lib/api";
import { IDLE, measureRange, measureReducer, shadedRange, type MeasureState } from "@/lib/measure";

const bar = (date: string, close: number, high = close + 1, low = close - 1): PriceBar => ({
  date,
  open: close,
  high,
  low,
  close,
  volume: 1000,
});

const BARS = [
  bar("2026-03-02", 100, 103, 98),
  bar("2026-03-03", 110, 115, 104),
  bar("2026-03-04", 90, 95, 85),
  bar("2026-03-05", 120, 121, 89),
];

describe("measureRange", () => {
  it("measures a rise: close-to-close change, trading days, high and low", () => {
    const m = measureRange(BARS, "2026-03-02", "2026-03-05");
    expect(m).toMatchObject({ change: 20, tradingDays: 4, high: 121, low: 85 });
    expect(m?.changePct).toBeCloseTo(20);
    expect(m?.start.date).toBe("2026-03-02");
    expect(m?.end.date).toBe("2026-03-05");
  });

  it("measures a fall", () => {
    const m = measureRange(BARS, "2026-03-03", "2026-03-04");
    expect(m?.change).toBe(-20);
    expect(m?.changePct).toBeCloseTo(-18.1818, 3);
  });

  it("doesn't care which way you drag", () => {
    expect(measureRange(BARS, "2026-03-05", "2026-03-02")).toEqual(measureRange(BARS, "2026-03-02", "2026-03-05"));
  });

  it("a single day is a zero change with that day's high and low", () => {
    expect(measureRange(BARS, "2026-03-03", "2026-03-03")).toMatchObject({
      change: 0,
      changePct: 0,
      tradingDays: 1,
      high: 115,
      low: 104,
    });
  });

  it("snaps to trading days inside the range and is null when there are none", () => {
    expect(measureRange(BARS, "2026-03-01", "2026-03-02")?.tradingDays).toBe(1);
    expect(measureRange(BARS, "2026-02-01", "2026-02-27")).toBeNull();
  });

  it("uses split-adjusted closes across a split", () => {
    // A 1-for-10 split on 2026-06-10. Raw closes went $1,000 -> $105 (a naive -89.5%); the API serves
    // the earlier bar adjusted to $100, so the real move is +5%.
    const adjusted = [bar("2026-06-09", 100), bar("2026-06-10", 102), bar("2026-06-11", 105)];
    const m = measureRange(adjusted, "2026-06-09", "2026-06-11");
    expect(m?.change).toBeCloseTo(5);
    expect(m?.changePct).toBeCloseTo(5);
    expect(m?.changePct).not.toBeCloseTo(-89.5);
  });
});

describe("measureReducer", () => {
  const run = (actions: Parameters<typeof measureReducer>[1][], from: MeasureState = IDLE) =>
    actions.reduce(measureReducer, from);

  it("mouse: press, drag and release selects the range", () => {
    const dragging = run([
      { type: "down", date: "2026-03-02", pointer: "mouse" },
      { type: "move", date: "2026-03-04" },
    ]);
    expect(shadedRange(dragging)).toEqual(["2026-03-02", "2026-03-04"]);
    expect(run([{ type: "up", date: "2026-03-05" }], dragging)).toEqual({
      kind: "selected",
      a: "2026-03-02",
      b: "2026-03-05",
    });
  });

  it("mouse: a click without dragging clears an existing selection", () => {
    const selected: MeasureState = { kind: "selected", a: "2026-03-02", b: "2026-03-05" };
    expect(
      run(
        [
          { type: "down", date: "2026-03-03", pointer: "mouse" },
          { type: "up", date: "2026-03-03" },
        ],
        selected,
      ),
    ).toEqual(IDLE);
  });

  it("touch: two taps select; tapping the anchor again clears", () => {
    const anchored = run([{ type: "down", date: "2026-03-02", pointer: "touch" }]);
    expect(shadedRange(anchored)).toEqual(["2026-03-02", "2026-03-02"]);
    expect(run([{ type: "down", date: "2026-03-04", pointer: "touch" }], anchored)).toEqual({
      kind: "selected",
      a: "2026-03-02",
      b: "2026-03-04",
    });
    expect(run([{ type: "down", date: "2026-03-02", pointer: "touch" }], anchored)).toEqual(IDLE);
  });

  it("move and up are ignored unless dragging; clear always resets", () => {
    expect(run([{ type: "move", date: "2026-03-03" }, { type: "up", date: "2026-03-03" }])).toEqual(IDLE);
    expect(run([{ type: "clear" }], { kind: "selected", a: "2026-03-02", b: "2026-03-05" })).toEqual(IDLE);
    expect(shadedRange(IDLE)).toBeNull();
  });
});
