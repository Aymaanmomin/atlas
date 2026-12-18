"use client";

import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  TickMarkType,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type MouseEventHandler,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import { useEffect, useMemo, useRef, useState } from "react";

import { useTheme } from "@/components/theme-toggle";
import type { PriceBar } from "@/lib/api";
import { asOfLabel, formatChange, formatTradeDate } from "@/lib/format";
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
              onClick={() => setRange(r)}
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
      {legend && <Legend {...legend} />}
      <div ref={container} className="h-[440px] w-full" aria-label="Price and volume chart" role="img" />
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
