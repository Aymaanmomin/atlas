import type { PriceBar } from "@/lib/api";

/** Summary of a date range on the chart. Bars are already split-adjusted by the API. */
export type Measurement = {
  start: PriceBar;
  end: PriceBar;
  /** End close minus start close, in dollars. */
  change: number;
  /** Change as a percent of the start close. */
  changePct: number;
  /** Bars in the range, both ends included. */
  tradingDays: number;
  /** Highest daily high and lowest daily low in the range. */
  high: number;
  low: number;
};

/**
 * Measure between two dates (in either order). Uses the bars whose date falls inside the range, so a
 * date on a weekend snaps to the nearest trading day inside it. Null when no bar is in the range.
 */
export function measureRange(bars: PriceBar[], a: string, b: string): Measurement | null {
  const [from, to] = a <= b ? [a, b] : [b, a];
  const inRange = bars.filter((bar) => bar.date >= from && bar.date <= to);
  const start = inRange[0];
  const end = inRange.at(-1);
  if (!start || !end) return null;
  const change = end.close - start.close;
  return {
    start,
    end,
    change,
    changePct: start.close > 0 ? (change / start.close) * 100 : 0,
    tradingDays: inRange.length,
    high: Math.max(...inRange.map((bar) => bar.high)),
    low: Math.min(...inRange.map((bar) => bar.low)),
  };
}

export type PointerKind = "mouse" | "pen" | "touch";

/**
 * Interaction state, kept out of the component so it can be tested without a canvas.
 * - Mouse/pen: press, drag, release. Releasing on the same bar (a click) clears.
 * - Touch: the first tap sets an anchor, the second tap completes the range; tapping the anchor again clears.
 */
export type MeasureState =
  | { kind: "idle" }
  | { kind: "dragging"; anchor: string; current: string }
  | { kind: "anchored"; anchor: string }
  | { kind: "selected"; a: string; b: string };

export type MeasureAction =
  | { type: "down"; date: string; pointer: PointerKind }
  | { type: "move"; date: string }
  | { type: "up"; date: string }
  | { type: "clear" };

export const IDLE: MeasureState = { kind: "idle" };

export function measureReducer(state: MeasureState, action: MeasureAction): MeasureState {
  switch (action.type) {
    case "clear":
      return IDLE;
    case "down":
      if (action.pointer === "touch") {
        if (state.kind !== "anchored") return { kind: "anchored", anchor: action.date };
        return state.anchor === action.date ? IDLE : { kind: "selected", a: state.anchor, b: action.date };
      }
      return { kind: "dragging", anchor: action.date, current: action.date };
    case "move":
      return state.kind === "dragging" && state.current !== action.date
        ? { ...state, current: action.date }
        : state;
    case "up":
      if (state.kind !== "dragging") return state;
      return state.anchor === action.date ? IDLE : { kind: "selected", a: state.anchor, b: action.date };
  }
}

/** The two dates to shade for a state, or null when nothing is shown. */
export function shadedRange(state: MeasureState): [string, string] | null {
  switch (state.kind) {
    case "dragging":
      return [state.anchor, state.current];
    case "anchored":
      return [state.anchor, state.anchor];
    case "selected":
      return [state.a, state.b];
    default:
      return null;
  }
}
