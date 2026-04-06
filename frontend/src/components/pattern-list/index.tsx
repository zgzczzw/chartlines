"use client";
import { useState, useEffect } from "react";
import {
  LINE_TYPE_LABELS, PATTERN_TYPE_LABELS,
  LINE_COLORS, PATTERN_COLORS,
  formatPercent, formatPrice,
  generateLineExplanation, generatePatternExplanation,
} from "@/lib/utils";
import type { DetectedLine, DetectedPattern } from "@/lib/api";

const LS_NOTES = "cl_notes";

function loadNotes(): Record<string, string> {
  try {
    return JSON.parse(localStorage.getItem(LS_NOTES) ?? "{}");
  } catch {
    return {};
  }
}

function saveNote(id: string, text: string) {
  const notes = loadNotes();
  if (text.trim()) notes[id] = text;
  else delete notes[id];
  localStorage.setItem(LS_NOTES, JSON.stringify(notes));
}

interface Props {
  lines: DetectedLine[];
  patterns: DetectedPattern[];
  visibleIds: Set<string>;
  onToggleId: (id: string) => void;
  onToggleGroup: (ids: string[]) => void;
  onHideAll: () => void;
  onShowAll: () => void;
}

export default function PatternList({ lines, patterns, visibleIds, onToggleId, onToggleGroup, onHideAll, onShowAll }: Props) {
  const [notes, setNotes] = useState<Record<string, string>>({});

  useEffect(() => {
    setNotes(loadNotes());
  }, []);

  function handleNoteChange(id: string, text: string) {
    setNotes((prev) => {
      const next = { ...prev };
      if (text.trim()) next[id] = text;
      else delete next[id];
      return next;
    });
    saveNote(id, text);
  }

  const groupedLines = groupBy(
    [...lines].sort((a, b) => new Date(b.detected_at).getTime() - new Date(a.detected_at).getTime()),
    (l) => l.line_type,
  );
  const groupedPatterns = groupBy(
    [...patterns].sort((a, b) => new Date(b.detected_at).getTime() - new Date(a.detected_at).getTime()),
    (p) => p.pattern_type,
  );

  const totalVisible = visibleIds.size;
  const hasAny = lines.length > 0 || patterns.length > 0;

  return (
    <div className="flex flex-col gap-2">
      {hasAny && (
        <div className="flex items-center justify-between px-1">
          <span className="text-xs text-[var(--text-muted)]">{totalVisible} 条显示中</span>
          <div className="flex gap-1">
            <button
              onClick={onShowAll}
              className="text-xs px-2 py-0.5 rounded border border-[var(--border)] text-[var(--text-muted)] hover:text-white transition-colors"
            >
              全部显示
            </button>
            <button
              onClick={onHideAll}
              disabled={totalVisible === 0}
              className="text-xs px-2 py-0.5 rounded border border-[var(--border)] text-[var(--text-muted)] hover:text-white transition-colors disabled:opacity-30"
            >
              全部隐藏
            </button>
          </div>
        </div>
      )}
      {Object.entries(groupedLines).map(([type, items]) => {
        const groupIds = items.map((l) => `l-${l.id}`);
        return (
          <Group
            key={type}
            title={LINE_TYPE_LABELS[type] ?? type}
            color={LINE_COLORS[type] ?? "#888"}
            groupIds={groupIds}
            visibleIds={visibleIds}
            onToggleGroup={() => onToggleGroup(groupIds)}
          >
            {items.map((line) => (
              <LineItem
                key={line.id}
                line={line}
                id={`l-${line.id}`}
                visible={visibleIds.has(`l-${line.id}`)}
                note={notes[`l-${line.id}`] ?? ""}
                onToggleVisible={() => onToggleId(`l-${line.id}`)}
                onNoteChange={(t) => handleNoteChange(`l-${line.id}`, t)}
              />
            ))}
          </Group>
        );
      })}

      {Object.entries(groupedPatterns).map(([type, items]) => {
        const groupIds = items.map((p) => `p-${p.id}`);
        return (
          <Group
            key={type}
            title={PATTERN_TYPE_LABELS[type] ?? type}
            color={PATTERN_COLORS[type] ?? "#a855f7"}
            groupIds={groupIds}
            visibleIds={visibleIds}
            onToggleGroup={() => onToggleGroup(groupIds)}
          >
            {items.map((p) => (
              <PatternItem
                key={p.id}
                pattern={p}
                id={`p-${p.id}`}
                visible={visibleIds.has(`p-${p.id}`)}
                note={notes[`p-${p.id}`] ?? ""}
                onToggleVisible={() => onToggleId(`p-${p.id}`)}
                onNoteChange={(t) => handleNoteChange(`p-${p.id}`, t)}
              />
            ))}
          </Group>
        );
      })}

      {lines.length === 0 && patterns.length === 0 && (
        <div className="text-[var(--text-muted)] text-sm text-center py-8">
          暂无检测结果，请先选择交易对并分析
        </div>
      )}
    </div>
  );
}

// ── 组头 ──────────────────────────────────────────────────────────────────

function Group({
  title, color, groupIds, visibleIds, onToggleGroup, children,
}: {
  title: string; color: string; groupIds: string[];
  visibleIds: Set<string>; onToggleGroup: () => void;
  children: React.ReactNode;
}) {
  const [expanded, setExpanded] = useState(true);
  const visibleCount = groupIds.filter((id) => visibleIds.has(id)).length;
  const allVisible = visibleCount === groupIds.length;
  const someVisible = visibleCount > 0;

  return (
    <div className="card p-3">
      <div className="flex items-center gap-2 mb-1">
        <button
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-2 flex-1 min-w-0 text-left"
        >
          <span className="w-2.5 h-2.5 rounded-sm shrink-0" style={{ background: color, opacity: someVisible ? 1 : 0.3 }} />
          <span className="text-sm font-medium text-white truncate">{title}</span>
          <span className="text-xs text-[var(--text-muted)] shrink-0">({groupIds.length})</span>
          <span className="text-xs text-[var(--text-muted)] ml-auto shrink-0">{expanded ? "▲" : "▼"}</span>
        </button>
        <button
          onClick={onToggleGroup}
          className={`text-xs px-2 py-0.5 rounded border shrink-0 transition-colors ${
            allVisible
              ? "border-blue-500/50 text-blue-400 bg-blue-500/10"
              : "border-[var(--border)] text-[var(--text-muted)] hover:text-white"
          }`}
        >
          {allVisible ? "全隐" : "全显"}
        </button>
      </div>
      {expanded && <div className="flex flex-col">{children}</div>}
    </div>
  );
}

// ── 单条线形 ──────────────────────────────────────────────────────────────

function LineItem({ line, id, visible, note, onToggleVisible, onNoteChange }: {
  line: DetectedLine; id: string; visible: boolean; note: string;
  onToggleVisible: () => void; onNoteChange: (t: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const price = (line.params as { price?: number })?.price;
  const hasNote = note.trim().length > 0;

  return (
    <div className={`border-t border-[var(--border)] ${!visible ? "opacity-50" : ""}`}>
      {/* 主行 */}
      <div className="flex items-center gap-1 py-1.5 px-1">
        {/* 展开按钮（占主要点击区域） */}
        <button
          onClick={() => setOpen(!open)}
          className="flex-1 flex items-center gap-2 text-xs text-left min-w-0"
        >
          <span className={`transition-transform text-[var(--text-muted)] ${open ? "rotate-90" : ""}`}>▶</span>
          <span className={visible ? "text-white" : "text-[var(--text-muted)]"}>
            {price ? formatPrice(price) : `${line.points.length} 个触点`}
          </span>
          <span className="text-[var(--text-muted)] ml-auto shrink-0">强度 {formatPercent(line.strength)}</span>
          {hasNote && <span className="text-yellow-400 shrink-0" title="有备注">●</span>}
        </button>
        {/* 可见性切换圆点 */}
        <button
          onClick={onToggleVisible}
          className="shrink-0 ml-1"
          title={visible ? "点击隐藏" : "点击显示"}
        >
          <span className={`w-3 h-3 rounded-full border block transition-colors ${
            visible ? "bg-blue-500 border-blue-500" : "border-[var(--border)]"
          }`} />
        </button>
      </div>

      {/* 展开详情 */}
      {open && (
        <div className="mx-1 mb-2 px-3 py-2 bg-[var(--bg)] rounded text-xs flex flex-col gap-2">
          {/* 自动解释 */}
          {generateLineExplanation(line) && (
            <p className="text-[var(--text-muted)] leading-relaxed border-b border-[var(--border)] pb-2">
              {generateLineExplanation(line)}
            </p>
          )}
          <div className="flex flex-col gap-1 text-[var(--text-muted)]">
            {price && <Row label="价位" value={formatPrice(price)} />}
            <Row label="触点数" value={`${line.points.length}`} />
            <Row label="强度" value={formatPercent(line.strength)} />
            <Row label="检测时间" value={new Date(line.detected_at).toLocaleString("zh-CN")} />
            {line.points.length > 0 && (
              <Row
                label="最近触点"
                value={new Date(Math.max(...line.points.map((p) => p.time * 1000))).toLocaleString("zh-CN")}
              />
            )}
          </div>
          <textarea
            value={note}
            onChange={(e) => onNoteChange(e.target.value)}
            placeholder="写点备注..."
            rows={2}
            className="w-full bg-[var(--bg-card)] border border-[var(--border)] text-white text-xs rounded px-2 py-1.5 resize-none focus:outline-none focus:border-blue-500 placeholder:text-[var(--text-muted)]"
          />
        </div>
      )}
    </div>
  );
}

// ── 单条形态 ──────────────────────────────────────────────────────────────

function PatternItem({ pattern, id, visible, note, onToggleVisible, onNoteChange }: {
  pattern: DetectedPattern; id: string; visible: boolean; note: string;
  onToggleVisible: () => void; onNoteChange: (t: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const hasNote = note.trim().length > 0;

  return (
    <div className={`border-t border-[var(--border)] ${!visible ? "opacity-50" : ""}`}>
      {/* 主行 */}
      <div className="flex items-center gap-1 py-1.5 px-1">
        <button
          onClick={() => setOpen(!open)}
          className="flex-1 flex items-center gap-2 text-xs text-left min-w-0"
        >
          <span className={`transition-transform text-[var(--text-muted)] ${open ? "rotate-90" : ""}`}>▶</span>
          <span className={visible ? "text-white" : "text-[var(--text-muted)]"}>
            {pattern.target_price ? `目标 ${formatPrice(pattern.target_price)}` : pattern.status}
          </span>
          <span className="text-[var(--text-muted)] ml-auto shrink-0">置信度 {formatPercent(pattern.confidence)}</span>
          {hasNote && <span className="text-yellow-400 shrink-0" title="有备注">●</span>}
        </button>
        <button
          onClick={onToggleVisible}
          className="shrink-0 ml-1"
          title={visible ? "点击隐藏" : "点击显示"}
        >
          <span className={`w-3 h-3 rounded-full border block transition-colors ${
            visible ? "bg-blue-500 border-blue-500" : "border-[var(--border)]"
          }`} />
        </button>
      </div>

      {/* 展开详情 */}
      {open && (
        <div className="mx-1 mb-2 px-3 py-2 bg-[var(--bg)] rounded text-xs flex flex-col gap-2">
          {/* 自动解释 */}
          {generatePatternExplanation(pattern) && (
            <p className="text-[var(--text-muted)] leading-relaxed border-b border-[var(--border)] pb-2">
              {generatePatternExplanation(pattern)}
            </p>
          )}
          <div className="flex flex-col gap-1 text-[var(--text-muted)]">
            <Row label="置信度" value={formatPercent(pattern.confidence)} />
            <Row label="状态" value={pattern.status} />
            {pattern.target_price && <Row label="目标价" value={formatPrice(pattern.target_price)} />}
            <Row label="关键点数" value={`${pattern.points.length}`} />
            <Row label="检测时间" value={new Date(pattern.detected_at).toLocaleString("zh-CN")} />
          </div>
          <textarea
            value={note}
            onChange={(e) => onNoteChange(e.target.value)}
            placeholder="写点备注..."
            rows={2}
            className="w-full bg-[var(--bg-card)] border border-[var(--border)] text-white text-xs rounded px-2 py-1.5 resize-none focus:outline-none focus:border-blue-500 placeholder:text-[var(--text-muted)]"
          />
        </div>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-2">
      <span>{label}</span>
      <span className="text-white text-right">{value}</span>
    </div>
  );
}

function groupBy<T>(arr: T[], key: (item: T) => string): Record<string, T[]> {
  return arr.reduce<Record<string, T[]>>((acc, item) => {
    const k = key(item);
    (acc[k] ??= []).push(item);
    return acc;
  }, {});
}
