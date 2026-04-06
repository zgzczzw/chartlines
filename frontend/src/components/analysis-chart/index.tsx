"use client";
import { useEffect, useRef, useState } from "react";
import {
  createChart,
  ColorType,
  LineStyle,
  type IChartApi,
  type ISeriesApi,
  type IPriceLine,
  type CandlestickData,
  type Time,
} from "lightweight-charts";
import type { DetectedLine, DetectedPattern, KlineItem } from "@/lib/api";
import { LINE_COLORS, PATTERN_COLORS } from "@/lib/utils";

interface Props {
  klines: KlineItem[];
  lines: DetectedLine[];
  patterns: DetectedPattern[];
  visibleIds: Set<string>;
}

export default function AnalysisChart({ klines, lines, patterns, visibleIds }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [height] = useState(() => (typeof window !== "undefined" && window.innerWidth < 1024 ? 300 : 520));
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<"Candlestick"> | null>(null);

  // 追踪所有叠加的 series 和 price line，用于清理
  const overlaySeriesRef = useRef<ISeriesApi<"Line">[]>([]);
  const priceLinesRef = useRef<IPriceLine[]>([]);

  // 初始化图表（只跑一次）
  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0f1117" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "#1e2130" },
        horzLines: { color: "#1e2130" },
      },
      crosshair: { mode: 1 },
      rightPriceScale: { borderColor: "#2a2d3a" },
      timeScale: { borderColor: "#2a2d3a", timeVisible: true },
      width: containerRef.current.clientWidth,
      height,
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#22c55e",
      downColor: "#ef4444",
      borderUpColor: "#22c55e",
      borderDownColor: "#ef4444",
      wickUpColor: "#22c55e",
      wickDownColor: "#ef4444",
    });

    chartRef.current = chart;
    candleRef.current = candleSeries;

    const ro = new ResizeObserver(() => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    });
    ro.observe(containerRef.current);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [height]);

  // 更新 K 线数据
  useEffect(() => {
    if (!candleRef.current || klines.length === 0) return;
    const data: CandlestickData[] = klines.map((k) => ({
      time: k.time as Time,
      open: k.open,
      high: k.high,
      low: k.low,
      close: k.close,
    }));
    candleRef.current.setData(data);
    chartRef.current?.timeScale().fitContent();
    chartRef.current?.priceScale("right").applyOptions({ autoScale: true });
  }, [klines]);

  // 绘制线形叠加 — 每次先清除旧的，再画可见的
  useEffect(() => {
    const chart = chartRef.current;
    const candle = candleRef.current;
    if (!chart || !candle) return;

    // 1. 清除上次的所有叠加 series
    for (const s of overlaySeriesRef.current) {
      try { chart.removeSeries(s); } catch {}
    }
    overlaySeriesRef.current = [];

    // 2. 清除上次的所有 price line
    for (const pl of priceLinesRef.current) {
      try { candle.removePriceLine(pl); } catch {}
    }
    priceLinesRef.current = [];

    if (klines.length === 0) return;

    // 3. 重新绘制可见的线形
    for (const line of lines) {
      if (!visibleIds.has(`l-${line.id}`)) continue;
      const color = LINE_COLORS[line.line_type] ?? "#888";

      if (line.line_type === "support" || line.line_type === "resistance") {
        const price = (line.params as { price?: number })?.price ?? line.points[0]?.price;
        if (price) {
          const pl = candle.createPriceLine({
            price,
            color,
            lineWidth: 1,
            lineStyle: LineStyle.Dashed,
            axisLabelVisible: true,
            title: line.line_type === "support" ? "S" : "R",
          });
          priceLinesRef.current.push(pl);
        }
      } else if (line.line_type === "channel_up" || line.line_type === "channel_down") {
        // 通道：分别画上下两条轨道
        const params = line.params as { rail1?: { time: number; price: number }[]; rail2?: { time: number; price: number }[] };
        const rails = [params.rail1 ?? line.points, params.rail2].filter(Boolean) as { time: number; price: number }[][];
        for (const rail of rails) {
          const series = chart.addLineSeries({
            color,
            lineWidth: 1,
            lineStyle: LineStyle.Dashed,
            priceLineVisible: false,
            lastValueVisible: false,
            crosshairMarkerVisible: false,
          });
          const pts = rail
            .filter((p) => p.time && p.price)
            .map((p) => ({ time: p.time as Time, value: p.price }))
            .sort((a, b) => (a.time as number) - (b.time as number));
          if (pts.length >= 2) series.setData(pts);
          overlaySeriesRef.current.push(series);
        }
      } else if (line.points.length >= 2) {
        const series = chart.addLineSeries({
          color,
          lineWidth: 1,
          lineStyle: LineStyle.Solid,
          priceLineVisible: false,
          lastValueVisible: false,
          crosshairMarkerVisible: false,
        });
        const pts = line.points
          .filter((p) => p.time && p.price)
          .map((p) => ({ time: p.time as Time, value: p.price }))
          .sort((a, b) => (a.time as number) - (b.time as number));
        if (pts.length >= 2) series.setData(pts);
        overlaySeriesRef.current.push(series);
      }
    }

    // 4. 重新绘制可见的形态
    for (const pattern of patterns) {
      if (!visibleIds.has(`p-${pattern.id}`)) continue;
      if (pattern.points.length < 2) continue;
      const color = PATTERN_COLORS[pattern.pattern_type] ?? "#a855f7";
      const series = chart.addLineSeries({
        color,
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        priceLineVisible: false,
        lastValueVisible: false,
        crosshairMarkerVisible: false,
      });
      const pts = pattern.points
        .filter((p) => p.time && p.price)
        .map((p) => ({ time: p.time as Time, value: p.price }))
        .sort((a, b) => (a.time as number) - (b.time as number));
      if (pts.length >= 2) series.setData(pts);
      overlaySeriesRef.current.push(series);
    }
  }, [lines, patterns, visibleIds, klines]);

  return <div ref={containerRef} className="w-full rounded-lg overflow-hidden h-[300px] lg:h-[520px]" />;
}
