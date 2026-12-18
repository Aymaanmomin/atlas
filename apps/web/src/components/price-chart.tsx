"use client";

import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  TickMarkType,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type Logical,
  type MouseEventHandler,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useTheme } from "@/components/theme-toggle";
import type { PriceBar } from "@/lib/api";
import { asOfLabel, formatChange, formatTradeDate } from "@/lib/format";
import {
  IDLE,
  measureRange,
  measureReducer,
  shadedRange,
  type MeasureAction,
  type MeasureState,
  type Measurement,
  type PointerKind,
} from "@/lib/measure";
import { formatPrice, formatVolume } from "@/lib/prices";
import { RANGES, sliceRange, type Range } from "@/lib/ranges";
import { SELECTED } from "@/lib/ui";
import { cn } from "@/lib/utils";

type ChartColors = { up: string; down: string; text: string; grid: string; border: string };

/** Chart colors come from the theme tokens in globals.css, so both themes stay in one place. */
function readChartColors(): ChartColors {
  const css = getComputedStyle(document.documentElement);
  const v = (name: string) => css.getPropertyValue(name).trim();
  return {
    up: v("--gain"),
    down: v("--loss"),
    text: v("--muted-foreground"),
    grid: v("--chart-grid"),
    border: v("--border"),
  };
}

const VOLUME_PANE_PX = 88;

/** Axis labels: year, month name, or "Mar 3" for day ticks (the default shows a bare "3"). */
function formatTick(time: Time, type: TickMarkType): string {
  if (typeof time !== "number") return "";
  const d = new Date(time * 1000);
  const opts: Intl.DateTimeFormatOptions =
    type === TickMarkType.Year
      ? { year: "numeric" }
      : type === TickMarkType.Month
        ? { month: "short" }
        : { month: "short", day: "numeric" };
  return d.toLocaleDateString("en-US", { ...opts, timeZone: "UTC" });
}

const toTime = (iso: string) => (Date.parse(`${iso}T00:00:00Z`) / 1000) as UTCTimestamp;

const SUMMARY_WIDTH = 240;
const TAP_SLOP_PX = 10;

type BandGeometry = { left: number; width: number; height: number; chartWidth: number };

/** Pixel box of the shaded range over the price pane, from the chart's own coordinate system. */
function bandGeometry(
  c: IChartApi | null,
  visible: PriceBar[],
  shade: [string, string] | null,
): BandGeometry | null {
  if (!c || !shade) return null;
  const i = visible.findIndex((b) => b.date === shade[0]);
  const j = visible.findIndex((b) => b.date === shade[1]);
  if (i < 0 || j < 0) return null;
  const ts = c.timeScale();
  const x1 = ts.logicalToCoordinate(Math.min(i, j) as Logical);
  const x2 = ts.logicalToCoordinate(Math.max(i, j) as Logical);
  if (x1 === null || x2 === null) return null;
  const half = Math.max(ts.options().barSpacing / 2, 2);
  return {
    left: x1 - half,
    width: x2 - x1 + 2 * half,
    height: c.panes()[0]?.getHeight() ?? 0,
    chartWidth: ts.width(),
  };
}

/** Candlestick + volume chart over the full 2-year series; range buttons slice it client-side. */
export function PriceChart({ bars, asOf }: { bars: PriceBar[]; asOf: string | null }) {
  const [range, setRange] = useState<Range>("1Y");
  const container = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const candles = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volume = useRef<ISeriesApi<"Histogram"> | null>(null);
  const visible = useMemo(() => sliceRange(bars, range, asOf), [bars, range, asOf]);
  const [hover, setHover] = useState<number | null>(null);
  // Legend: the hovered bar, else the latest one in range. Change is vs the previous trading day.
  const legend = useMemo(() => {
    const i = hover === null ? bars.length - 1 : bars.findIndex((b) => toTime(b.date) === hover);
    if (i < 0 || !bars[i]) return null;
    const prev = bars[i - 1];
    return { bar: bars[i], changePct: prev ? ((bars[i].close - prev.close) / prev.close) * 100 : null };
  }, [bars, hover]);

  useEffect(() => {
    if (!container.current) return;
    const c = createChart(container.current, {
      autoSize: true,
      crosshair: { mode: 0 },
      // A drag on the chart measures a range, so the chart itself doesn't pan or zoom; the range
      // buttons are the navigation. This also leaves vertical page scrolling to the browser on touch.
      handleScroll: false,
      handleScale: false,
      // Keep the chosen range in view when the window resizes (default keeps bar spacing instead).
      timeScale: { lockVisibleTimeRangeOnResize: true, tickMarkFormatter: formatTick },
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        attributionLogo: true,
        fontFamily: "var(--font-geist-sans), system-ui, sans-serif",
        panes: { enableResize: false },
      },
    });
    candles.current = c.addSeries(CandlestickSeries, { borderVisible: false });
    candles.current.priceScale().applyOptions({ scaleMargins: { top: 0.08, bottom: 0.04 } });
    // Volume gets its own pane and scale, so its bars never sit next to price labels.
    volume.current = c.addSeries(
      HistogramSeries,
      { priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false },
      1,
    );
    c.panes()[1]?.setHeight(VOLUME_PANE_PX);
    const onMove: MouseEventHandler<Time> = (param) => {
      setHover(typeof param.time === "number" ? param.time : null);
    };
    c.subscribeCrosshairMove(onMove);
    chart.current = c;
    return () => {
      c.unsubscribeCrosshairMove(onMove);
      c.remove();
      chart.current = candles.current = volume.current = null;
    };
  }, []);

  // Drag-to-measure. stateRef mirrors `measure` for event handlers and chart callbacks.
  const box = useRef<HTMLDivElement>(null);
  const stateRef = useRef<MeasureState>(IDLE);
  const touchStart = useRef<{ x: number; y: number } | null>(null);
  const [measure, setMeasure] = useState<MeasureState>(IDLE);
  const [band, setBand] = useState<BandGeometry | null>(null);

  const apply = useCallback(
    (action: MeasureAction) => {
      const next = measureReducer(stateRef.current, action);
      if (next === stateRef.current) return;
      stateRef.current = next;
      setMeasure(next);
      setBand(bandGeometry(chart.current, visible, shadedRange(next)));
    },
    [visible],
  );

  /** The trading day under a viewport x position (nearest bar, clamped to the range). */
  const dateAt = (clientX: number): string | null => {
    const c = chart.current;
    const el = container.current;
    if (!c || !el || visible.length === 0) return null;
    const logical = c.timeScale().coordinateToLogical(clientX - el.getBoundingClientRect().left);
    if (logical === null) return null;
    const i = Math.min(Math.max(Math.round(logical), 0), visible.length - 1);
    return visible[i]?.date ?? null;
  };

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    if (e.pointerType === "touch") {
      touchStart.current = { x: e.clientX, y: e.clientY }; // a tap is decided on pointerup
      return;
    }
    const date = dateAt(e.clientX);
    if (!date) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    apply({ type: "down", date, pointer: e.pointerType as PointerKind });
  };
  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (stateRef.current.kind !== "dragging") return;
    const date = dateAt(e.clientX);
    if (date) apply({ type: "move", date });
  };
  const onPointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    const date = dateAt(e.clientX);
    if (e.pointerType === "touch") {
      const start = touchStart.current;
      touchStart.current = null;
      const moved = start && Math.hypot(e.clientX - start.x, e.clientY - start.y) > TAP_SLOP_PX;
      if (start && !moved && date) apply({ type: "down", date, pointer: "touch" });
      return;
    }
    if (stateRef.current.kind === "dragging" && date) apply({ type: "up", date });
  };
  const onPointerCancel = () => {
    touchStart.current = null; // the browser took the gesture (e.g. a scroll)
    if (stateRef.current.kind === "dragging") apply({ type: "clear" });
  };

  // Keep the band glued to its bars when the chart re-lays out (resize, new range, fit).
  useEffect(() => {
    const c = chart.current;
    if (!c) return;
    const relayout = () => setBand(bandGeometry(c, visible, shadedRange(stateRef.current)));
    c.timeScale().subscribeVisibleLogicalRangeChange(relayout);
    c.timeScale().subscribeSizeChange(relayout);
    return () => {
      c.timeScale().unsubscribeVisibleLogicalRangeChange(relayout);
      c.timeScale().unsubscribeSizeChange(relayout);
    };
  }, [visible]);

  // Esc or a press anywhere outside the chart clears the measurement.
  const active = measure.kind !== "idle";
  useEffect(() => {
    if (!active) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") apply({ type: "clear" });
    };
    const onDown = (e: PointerEvent) => {
      if (!box.current?.contains(e.target as Node)) apply({ type: "clear" });
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onDown);
    };
  }, [active, apply]);

  const shade = shadedRange(measure);
  const measurement = shade && measure.kind !== "anchored" ? measureRange(visible, shade[0], shade[1]) : null;

  // Re-read the tokens whenever the theme flips, so the chart recolors on an open page.
  const theme = useTheme();
  const [colors, setColors] = useState<ChartColors | null>(null);
  useEffect(() => {
    const next = readChartColors();
    setColors(next); // eslint-disable-line react-hooks/set-state-in-effect -- CSS vars are only readable after paint
    chart.current?.applyOptions({
      layout: { textColor: next.text, panes: { separatorColor: next.border } },
      grid: { vertLines: { color: next.grid }, horzLines: { color: next.grid } },
      rightPriceScale: { borderColor: next.border },
      timeScale: { borderColor: next.border },
    });
    candles.current?.applyOptions({
      upColor: next.up,
      downColor: next.down,
      wickUpColor: next.up,
      wickDownColor: next.down,
    });
  }, [theme]);

  useEffect(() => {
    candles.current?.setData(
      visible.map((b) => ({ time: toTime(b.date), open: b.open, high: b.high, low: b.low, close: b.close })),
    );
    chart.current?.timeScale().fitContent();
  }, [visible]);

  useEffect(() => {
    if (!colors) return;
    volume.current?.setData(
      visible.map((b) => ({
        time: toTime(b.date),
        value: b.volume,
        // 40% alpha: volume stays secondary to the candles
        color: `${b.close >= b.open ? colors.up : colors.down}66`,
      })),
    );
  }, [visible, colors]);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div role="group" aria-label="Chart range" className="flex gap-1">
          {RANGES.map((r) => (
            <button
              key={r}
              type="button"
              aria-pressed={r === range}
              onClick={() => {
                apply({ type: "clear" });
                setRange(r);
              }}
              className={cn(
                "min-h-8 min-w-10 rounded-md px-2.5 text-xs font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
                r === range && SELECTED,
              )}
            >
              {r}
            </button>
          ))}
        </div>
        <p className="text-xs text-pretty text-muted-foreground" data-testid="as-of">
          {asOfLabel(asOf)} · Split-adjusted · Not real-time
        </p>
      </div>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        {legend && <Legend {...legend} />}
        <p className="text-xs text-muted-foreground">
          <span className="pointer-coarse:hidden">Drag across the chart to measure</span>
          <span className="hidden pointer-coarse:inline">Tap two points to measure</span>
        </p>
      </div>
      <div ref={box} className="relative">
        <div
          ref={container}
          className="h-[440px] w-full cursor-crosshair touch-pan-y select-none"
          aria-label="Price and volume chart"
          role="img"
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerCancel}
        />
        {band && (
          <div
            aria-hidden
            className="pointer-events-none absolute top-0 z-10 border-x border-brand/60 bg-brand/10"
            style={{ left: band.left, width: band.width, height: band.height }}
          />
        )}
        {band && (measurement || measure.kind === "anchored") && (
          <div
            className="pointer-events-none absolute top-2 z-20 rounded-lg border border-border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-md"
            style={{
              width: SUMMARY_WIDTH,
              left: Math.min(
                Math.max(band.left + band.width / 2 - SUMMARY_WIDTH / 2, 4),
                Math.max(band.chartWidth - SUMMARY_WIDTH - 4, 4),
              ),
            }}
          >
            {measurement ? <MeasureSummary m={measurement} /> : <p>Tap a second point to measure.</p>}
          </div>
        )}
        <p role="status" className="sr-only">
          {measure.kind === "selected" && measurement ? spokenMeasurement(measurement) : ""}
        </p>
      </div>
      {visible.length === 0 && (
        <p className="text-sm text-muted-foreground">No price data for this range.</p>
      )}
    </div>
  );
}

function Legend({ bar, changePct }: { bar: PriceBar; changePct: number | null }) {
  const c = formatChange(changePct);
  const item = (label: string, value: string) => (
    <span>
      <span className="text-muted-foreground">{label}</span> {value}
    </span>
  );
  return (
    <p className="flex flex-wrap gap-x-4 gap-y-1 text-xs tabular-nums">
      <span className="font-medium">{formatTradeDate(bar.date)}</span>
      {item("O", formatPrice(bar.open))}
      {item("H", formatPrice(bar.high))}
      {item("L", formatPrice(bar.low))}
      {item("C", formatPrice(bar.close))}
      <span className={cn(c.tone === "gain" && "text-gain", c.tone === "loss" && "text-loss")}>
        <span aria-hidden>
          {c.arrow && `${c.arrow} `}
          {c.value}
        </span>
        <span className="sr-only">{c.spoken}</span>
      </span>
      {item("Vol", formatVolume(bar.volume))}
    </p>
  );
}

function MeasureSummary({ m }: { m: Measurement }) {
  const c = formatChange(m.changePct);
  return (
    <div className="flex flex-col gap-1 tabular-nums" aria-hidden>
      <p className="font-medium">
        {formatTradeDate(m.start.date)} → {formatTradeDate(m.end.date)}
      </p>
      <p
        className={cn(
          "text-sm font-semibold",
          c.tone === "gain" && "text-gain",
          c.tone === "loss" && "text-loss",
          (c.tone === "flat" || c.tone === "none") && "text-muted-foreground",
        )}
      >
        {c.arrow && `${c.arrow} `}${formatPrice(Math.abs(m.change))} ({c.value})
      </p>
      <p className="text-muted-foreground">
        {m.tradingDays} trading {m.tradingDays === 1 ? "day" : "days"}
      </p>
      <p className="text-muted-foreground">
        High <span className="text-foreground">{formatPrice(m.high)}</span> · Low{" "}
        <span className="text-foreground">{formatPrice(m.low)}</span>
      </p>
    </div>
  );
}

function spokenMeasurement(m: Measurement): string {
  const c = formatChange(m.changePct);
  return (
    `From ${formatTradeDate(m.start.date)} to ${formatTradeDate(m.end.date)}: ${c.spoken}, ` +
    `${formatPrice(Math.abs(m.change))} dollars, over ${m.tradingDays} trading days. ` +
    `High ${formatPrice(m.high)}, low ${formatPrice(m.low)}.`
  );
}
