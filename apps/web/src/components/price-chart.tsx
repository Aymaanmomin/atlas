"use client";

import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { useEffect, useMemo, useRef, useState } from "react";

import type { PriceBar } from "@/lib/api";
import { asOfLabel } from "@/lib/format";
import { RANGES, sliceRange, type Range } from "@/lib/ranges";
import { cn } from "@/lib/utils";

const UP = "#26a69a";
const DOWN = "#ef5350";

const toTime = (iso: string) => (Date.parse(`${iso}T00:00:00Z`) / 1000) as UTCTimestamp;

/** Candlestick + volume chart over the full 2-year series; range buttons slice it client-side. */
export function PriceChart({ bars, asOf }: { bars: PriceBar[]; asOf: string | null }) {
  const [range, setRange] = useState<Range>("1Y");
  const container = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const candles = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volume = useRef<ISeriesApi<"Histogram"> | null>(null);
  const visible = useMemo(() => sliceRange(bars, range, asOf), [bars, range, asOf]);

  useEffect(() => {
    if (!container.current) return;
    const c = createChart(container.current, {
      autoSize: true,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#a1a1aa",
        attributionLogo: true,
      },
      grid: { vertLines: { color: "#27272a" }, horzLines: { color: "#27272a" } },
      rightPriceScale: { borderColor: "#3f3f46" },
      timeScale: { borderColor: "#3f3f46" },
      crosshair: { mode: 0 },
    });
    candles.current = c.addSeries(CandlestickSeries, {
      upColor: UP,
      downColor: DOWN,
      wickUpColor: UP,
      wickDownColor: DOWN,
      borderVisible: false,
    });
    // Candles use the top 75%; volume (its own scale) the bottom 20%.
    candles.current.priceScale().applyOptions({ scaleMargins: { top: 0.05, bottom: 0.25 } });
    volume.current = c.addSeries(HistogramSeries, {
      priceScaleId: "",
      priceFormat: { type: "volume" },
      lastValueVisible: false,
      priceLineVisible: false,
    });
    volume.current.priceScale().applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
    chart.current = c;
    return () => {
      c.remove();
      chart.current = candles.current = volume.current = null;
    };
  }, []);

  useEffect(() => {
    candles.current?.setData(
      visible.map((b) => ({ time: toTime(b.date), open: b.open, high: b.high, low: b.low, close: b.close })),
    );
    volume.current?.setData(
      visible.map((b) => ({
        time: toTime(b.date),
        value: b.volume,
        color: b.close >= b.open ? `${UP}66` : `${DOWN}66`,
      })),
    );
    chart.current?.timeScale().fitContent();
  }, [visible]);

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
                "rounded-md px-2.5 py-1 text-xs font-medium text-muted-foreground transition-colors hover:bg-muted",
                r === range && "bg-muted text-foreground",
              )}
            >
              {r}
            </button>
          ))}
        </div>
        <p className="text-xs text-muted-foreground" data-testid="as-of">
          {asOfLabel(asOf)} · Split-adjusted · Not real-time
        </p>
      </div>
      <div ref={container} className="h-[420px] w-full" aria-label="Price and volume chart" role="img" />
      {visible.length === 0 && (
        <p className="text-sm text-muted-foreground">No price data for this range.</p>
      )}
    </div>
  );
}
