"use client";
import { useState } from "react";
import useSWR, { mutate } from "swr";
import { api, type WatchListItem, type DetectedPattern } from "@/lib/api";
import Button from "@/components/ui/Button";
import Select from "@/components/ui/Select";
import { formatSymbol, formatPercent, PATTERN_TYPE_LABELS, TIMEFRAMES } from "@/lib/utils";
import Link from "next/link";

const fetcher = {
  watchlist: () => api.getWatchlist(),
  results: () => api.scanResults({ page_size: "100" }),
  status: () => api.scanStatus().catch(() => null),
};

export default function ScannerPage() {
  const { data: watchlist, isLoading: wlLoading } = useSWR("watchlist", fetcher.watchlist, { refreshInterval: 5000 });
  const { data: scanResults } = useSWR("scanner/results", fetcher.results, { refreshInterval: 10000 });
  const { data: scanStatus } = useSWR("scanner/status", fetcher.status, { refreshInterval: 3000 });

  const [newSymbol, setNewSymbol] = useState("");
  const [newTf, setNewTf] = useState("1h");
  const [scanning, setScanning] = useState(false);
  const [filterType, setFilterType] = useState("");
  const [addError, setAddError] = useState("");
  const [sideOpen, setSideOpen] = useState(false);

  async function handleAdd() {
    if (!newSymbol.trim()) return;
    setAddError("");
    try {
      await api.addWatchlist(newSymbol.trim().toUpperCase(), newTf);
      setNewSymbol("");
      mutate("watchlist");
    } catch (e: unknown) {
      setAddError(e instanceof Error ? e.message : "添加失败");
    }
  }

  async function handleDelete(id: number) {
    await api.deleteWatchlist(id);
    mutate("watchlist");
  }

  async function handleScan() {
    setScanning(true);
    try {
      await api.runScan();
      mutate("scanner/status");
      mutate("scanner/results");
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "扫描失败");
    } finally {
      setScanning(false);
    }
  }

  const filteredResults = (scanResults?.items ?? []).filter(
    (p) => !filterType || p.pattern_type === filterType
  );

  return (
    <div className="flex flex-col lg:flex-row gap-4">
      {/* ── 关注列表面板（移动端可折叠） ── */}
      <div className="lg:w-72 lg:shrink-0 flex flex-col gap-3">
        {/* 移动端折叠头 */}
        <button
          className="lg:hidden flex items-center justify-between card px-4 py-3"
          onClick={() => setSideOpen(!sideOpen)}
        >
          <span className="text-white font-semibold text-sm">关注列表 & 扫描</span>
          <span className="text-[var(--text-muted)] text-xs">{sideOpen ? "▲" : "▼"}</span>
        </button>

        <div className={`lg:flex flex-col gap-3 ${sideOpen ? "flex" : "hidden"}`}>
          {/* 添加 */}
          <div className="card p-4">
            <h2 className="font-semibold text-white mb-3 hidden lg:block">关注列表</h2>
            <div className="flex gap-2 mb-3">
              <input
                value={newSymbol}
                onChange={(e) => setNewSymbol(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === "Enter" && handleAdd()}
                placeholder="BTCUSDT"
                className="flex-1 bg-[var(--bg)] border border-[var(--border)] text-white text-sm rounded px-2 py-1.5 focus:outline-none focus:border-blue-500 min-w-0"
              />
              <Select value={newTf} onChange={setNewTf} options={TIMEFRAMES.map((t) => ({ value: t, label: t }))} />
            </div>
            {addError && <p className="text-red-400 text-xs mb-2">{addError}</p>}
            <Button onClick={handleAdd} className="w-full">添加</Button>
          </div>

          {/* 列表 */}
          <div className="card p-3 flex flex-col gap-1">
            {wlLoading && <span className="text-[var(--text-muted)] text-sm">加载中...</span>}
            {(watchlist ?? []).map((item: WatchListItem) => (
              <div key={item.id} className="flex items-center justify-between py-1.5 border-b border-[var(--border)] last:border-0">
                <div>
                  <span className="text-white text-sm">{formatSymbol(item.symbol)}</span>
                  <span className="text-[var(--text-muted)] text-xs ml-2">{item.timeframe}</span>
                </div>
                <Button variant="danger" size="sm" onClick={() => handleDelete(item.id)}>删除</Button>
              </div>
            ))}
            {!wlLoading && (watchlist ?? []).length === 0 && (
              <span className="text-[var(--text-muted)] text-sm">暂无关注</span>
            )}
          </div>

          {/* 扫描控制 */}
          <div className="card p-4">
            <Button
              onClick={handleScan}
              disabled={scanning || scanStatus?.status === "running"}
              className="w-full"
            >
              {scanning || scanStatus?.status === "running" ? "扫描中..." : "立即扫描"}
            </Button>
            {scanStatus && (
              <div className="mt-3 text-xs text-[var(--text-muted)] space-y-1">
                <div>状态：<span className={scanStatus.status === "completed" ? "text-green-400" : "text-yellow-400"}>{scanStatus.status}</span></div>
                <div>进度：{scanStatus.processed} / {scanStatus.total_symbols}</div>
                <div>新形态：{scanStatus.new_patterns}</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── 扫描结果 ── */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-3 flex-wrap">
          <h2 className="font-semibold text-white">扫描结果</h2>
          <Select
            value={filterType}
            onChange={setFilterType}
            options={[
              { value: "", label: "全部形态" },
              ...Object.entries(PATTERN_TYPE_LABELS).map(([v, l]) => ({ value: v, label: l })),
            ]}
          />
          <span className="text-[var(--text-muted)] text-sm">{filteredResults.length} 条</span>
        </div>

        {/* 桌面表格 */}
        <div className="card overflow-hidden hidden md:block">
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[600px]">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-muted)] text-xs">
                  <th className="text-left px-4 py-2">交易对</th>
                  <th className="text-left px-4 py-2">周期</th>
                  <th className="text-left px-4 py-2">形态</th>
                  <th className="text-left px-4 py-2">置信度</th>
                  <th className="text-left px-4 py-2">目标价</th>
                  <th className="text-left px-4 py-2">状态</th>
                  <th className="text-left px-4 py-2">时间</th>
                  <th className="px-4 py-2"></th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((p: DetectedPattern) => (
                  <tr key={p.id} className="border-b border-[var(--border)] hover:bg-white/5 transition-colors">
                    <td className="px-4 py-2 text-white font-medium">{formatSymbol(p.symbol)}</td>
                    <td className="px-4 py-2 text-[var(--text-muted)]">{p.timeframe}</td>
                    <td className="px-4 py-2 text-white">{PATTERN_TYPE_LABELS[p.pattern_type] ?? p.pattern_type}</td>
                    <td className="px-4 py-2">
                      <span className={p.confidence >= 0.7 ? "text-green-400" : "text-yellow-400"}>
                        {formatPercent(p.confidence)}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-[var(--text-muted)]">
                      {p.target_price ? p.target_price.toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-2">
                      <StatusBadge status={p.status} />
                    </td>
                    <td className="px-4 py-2 text-[var(--text-muted)] text-xs">
                      {new Date(p.detected_at).toLocaleString("zh-CN", { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })}
                    </td>
                    <td className="px-4 py-2">
                      <Link href={`/?symbol=${p.symbol}&timeframe=${p.timeframe}`} className="text-blue-400 hover:text-blue-300 text-xs">查看</Link>
                    </td>
                  </tr>
                ))}
                {filteredResults.length === 0 && (
                  <tr>
                    <td colSpan={8} className="px-4 py-8 text-center text-[var(--text-muted)]">
                      暂无结果，请先添加关注列表并运行扫描
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* 移动端卡片列表 */}
        <div className="md:hidden flex flex-col gap-2">
          {filteredResults.map((p: DetectedPattern) => (
            <div key={p.id} className="card p-3">
              <div className="flex items-start justify-between mb-1">
                <div>
                  <span className="text-white font-medium text-sm">{formatSymbol(p.symbol)}</span>
                  <span className="text-[var(--text-muted)] text-xs ml-2">{p.timeframe}</span>
                </div>
                <StatusBadge status={p.status} />
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-white">{PATTERN_TYPE_LABELS[p.pattern_type] ?? p.pattern_type}</span>
                <span className={p.confidence >= 0.7 ? "text-green-400" : "text-yellow-400"}>
                  {formatPercent(p.confidence)}
                </span>
              </div>
              <div className="flex items-center justify-between mt-1 text-xs text-[var(--text-muted)]">
                <span>{p.target_price ? `目标 ${p.target_price.toLocaleString()}` : "—"}</span>
                <Link href={`/?symbol=${p.symbol}&timeframe=${p.timeframe}`} className="text-blue-400">查看图表</Link>
              </div>
            </div>
          ))}
          {filteredResults.length === 0 && (
            <div className="card p-8 text-center text-[var(--text-muted)] text-sm">
              暂无结果，请先添加关注列表并运行扫描
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const cls =
    status === "forming" ? "bg-blue-600/20 text-blue-400" :
    status === "triggered" ? "bg-green-600/20 text-green-400" :
    "bg-gray-600/20 text-gray-400";
  return <span className={`text-xs px-1.5 py-0.5 rounded ${cls}`}>{status}</span>;
}
