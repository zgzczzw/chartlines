"use client";
import { useState, useCallback, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import dynamic from "next/dynamic";
import { api, type AnalyzeResult } from "@/lib/api";
import PatternList from "@/components/pattern-list";
import Select from "@/components/ui/Select";
import Button from "@/components/ui/Button";
import { TIMEFRAMES, formatSymbol } from "@/lib/utils";

const AnalysisChart = dynamic(() => import("@/components/analysis-chart"), { ssr: false });

const DEFAULT_SYMBOL = "BTCUSDT";
const DEFAULT_TIMEFRAME = "1h";
const LS_SYMBOL = "cl_symbol";
const LS_TIMEFRAME = "cl_timeframe";
const LS_VISIBLE_IDS = "cl_visible_ids";

function readLS(key: string, fallback: string): string {
  if (typeof window === "undefined") return fallback;
  return localStorage.getItem(key) ?? fallback;
}

function HomeContent({ urlSymbol, urlTimeframe }: { urlSymbol: string | null; urlTimeframe: string | null }) {
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const [symbolInput, setSymbolInput] = useState(() => urlSymbol ?? readLS(LS_SYMBOL, DEFAULT_SYMBOL));
  const [timeframe, setTimeframe] = useState(() => urlTimeframe ?? readLS(LS_TIMEFRAME, DEFAULT_TIMEFRAME));
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showList, setShowList] = useState(false);

  const [visibleIds, setVisibleIds] = useState<Set<string>>(() => {
    try {
      const raw = readLS(LS_VISIBLE_IDS, "");
      return raw ? new Set(JSON.parse(raw) as string[]) : new Set();
    } catch {
      return new Set();
    }
  });

  // 持久化 visibleIds
  useEffect(() => {
    localStorage.setItem(LS_VISIBLE_IDS, JSON.stringify([...visibleIds]));
  }, [visibleIds]);

  // 持久化 timeframe
  useEffect(() => {
    localStorage.setItem(LS_TIMEFRAME, timeframe);
  }, [timeframe]);

  const handleToggleId = useCallback((id: string) => {
    setVisibleIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  const handleHideAll = useCallback(() => {
    setVisibleIds(new Set());
  }, []);

  const handleShowAll = useCallback(() => {
    if (!result) return;
    const allIds = [
      ...result.lines.map((l) => `l-${l.id}`),
      ...result.patterns.map((p) => `p-${p.id}`),
    ];
    setVisibleIds(new Set(allIds));
  }, [result]);

  const handleToggleGroup = useCallback((ids: string[]) => {
    setVisibleIds((prev) => {
      const next = new Set(prev);
      const allVisible = ids.every((id) => prev.has(id));
      if (allVisible) ids.forEach((id) => next.delete(id));
      else ids.forEach((id) => next.add(id));
      return next;
    });
  }, []);

  const handleAnalyze = useCallback(async (sym?: string, tf?: string) => {
    const s = (sym ?? symbolInput).trim().toUpperCase();
    const t = tf ?? timeframe;
    if (!s) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.analyze(s, t);
      setSymbol(s);
      setResult(data);
      localStorage.setItem(LS_SYMBOL, s);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "分析失败");
    } finally {
      setLoading(false);
    }
  }, [symbolInput, timeframe]);

  // 时间周期切换时自动重新分析
  const handleTimeframeChange = useCallback((tf: string) => {
    setTimeframe(tf);
    handleAnalyze(undefined, tf);
  }, [handleAnalyze]);

  // 首次加载自动分析
  useEffect(() => { handleAnalyze(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const totalCount = (result?.lines.length ?? 0) + (result?.patterns.length ?? 0);

  return (
    <div className="flex flex-col gap-3">
      {/* 工具栏 */}
      <div className="flex items-center gap-2 flex-wrap">
        <input
          value={symbolInput}
          onChange={(e) => setSymbolInput(e.target.value.toUpperCase())}
          onKeyDown={(e) => e.key === "Enter" && handleAnalyze()}
          placeholder="如 BTCUSDT"
          className="bg-[var(--bg)] border border-[var(--border)] text-white text-sm rounded px-3 py-1.5 w-36 sm:w-44 focus:outline-none focus:border-blue-500"
        />
        <Select
          value={timeframe}
          onChange={handleTimeframeChange}
          options={TIMEFRAMES.map((t) => ({ value: t, label: t }))}
        />
        <Button onClick={() => handleAnalyze()} disabled={loading}>
          {loading ? "分析中..." : "分析"}
        </Button>
        {result && (
          <span className="text-[var(--text-muted)] text-xs sm:text-sm ml-auto sm:ml-0">
            {formatSymbol(symbol)} {result.lines.length}线 {result.patterns.length}态
          </span>
        )}
        {error && <span className="text-red-400 text-sm w-full sm:w-auto">{error}</span>}
      </div>

      {/* 主体 — 桌面横排，移动端竖排 */}
      <div className="flex flex-col lg:flex-row gap-3">
        {/* 图表 */}
        <div className="flex-1 card p-2 min-w-0">
          <AnalysisChart
            klines={result?.klines ?? []}
            lines={result?.lines ?? []}
            patterns={result?.patterns ?? []}
            visibleIds={visibleIds}
          />
        </div>

        {/* 结果列表 — 桌面固定侧栏，移动端折叠区块 */}
        <div className="lg:w-64 lg:shrink-0">
          <button
            className="lg:hidden w-full flex items-center justify-between card px-3 py-2 mb-2 text-sm"
            onClick={() => setShowList(!showList)}
          >
            <span className="text-white font-medium">检测结果</span>
            <span className="text-[var(--text-muted)]">
              {totalCount > 0 ? `${totalCount} 项` : "暂无"} {showList ? "▲" : "▼"}
            </span>
          </button>

          <div className={`lg:block ${showList ? "block" : "hidden"} lg:max-h-[560px] lg:overflow-y-auto`}>
            <PatternList
              lines={result?.lines ?? []}
              patterns={result?.patterns ?? []}
              visibleIds={visibleIds}
              onToggleId={handleToggleId}
              onToggleGroup={handleToggleGroup}
              onHideAll={handleHideAll}
              onShowAll={handleShowAll}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

function HomeSearchParamsReader() {
  const searchParams = useSearchParams();
  const urlSymbol = searchParams.get("symbol")?.toUpperCase() ?? null;
  const urlTimeframe = searchParams.get("timeframe") ?? null;
  return <HomeContent urlSymbol={urlSymbol} urlTimeframe={urlTimeframe} />;
}

export default function HomePage() {
  return (
    <Suspense fallback={<HomeContent urlSymbol={null} urlTimeframe={null} />}>
      <HomeSearchParamsReader />
    </Suspense>
  );
}
