"use client";
import { useState } from "react";
import useSWR, { mutate } from "swr";
import { api, type NotifyConfig, type NotifyLog, type Settings } from "@/lib/api";
import Button from "@/components/ui/Button";
import Select from "@/components/ui/Select";

export default function SettingsPage() {
  return (
    <div className="w-full max-w-2xl flex flex-col gap-6">
      <NotifySection />
      <NotifyLogsSection />
      <GlobalSettingsSection />
    </div>
  );
}

// ── 通知渠道 ──────────────────────────────────────────────────────────────

function NotifySection() {
  const { data: configs } = useSWR("notify/configs", api.getNotifyConfigs);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ channel: "bark", name: "", key: "", url: "" });
  const [testing, setTesting] = useState<number | null>(null);

  async function handleAdd() {
    const config: Record<string, string> = form.channel === "bark" ? { key: form.key } : { url: form.url };
    await api.createNotifyConfig({ channel: form.channel, name: form.name, config, enabled: true });
    setAdding(false);
    setForm({ channel: "bark", name: "", key: "", url: "" });
    mutate("notify/configs");
  }

  async function handleDelete(id: number) {
    await api.deleteNotifyConfig(id);
    mutate("notify/configs");
  }

  async function handleTest(id: number) {
    setTesting(id);
    try {
      const res = await api.testNotify(id);
      alert(res.success ? "测试通知发送成功" : "发送失败，请检查配置");
    } finally {
      setTesting(null);
    }
  }

  return (
    <section className="card p-4 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-semibold text-white">通知渠道</h2>
        <Button onClick={() => setAdding(!adding)} variant="ghost" size="sm">
          {adding ? "取消" : "+ 添加"}
        </Button>
      </div>

      {adding && (
        <div className="bg-[var(--bg)] rounded p-4 mb-4 flex flex-col gap-3">
          <div className="flex gap-3">
            <Select
              value={form.channel}
              onChange={(v) => setForm((f) => ({ ...f, channel: v }))}
              options={[{ value: "bark", label: "Bark (iOS)" }, { value: "webhook", label: "Webhook" }]}
            />
            <input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="名称（如：我的 iPhone）"
              className="flex-1 bg-[var(--bg-card)] border border-[var(--border)] text-white text-sm rounded px-3 py-1.5 focus:outline-none focus:border-blue-500"
            />
          </div>
          {form.channel === "bark" ? (
            <input
              value={form.key}
              onChange={(e) => setForm((f) => ({ ...f, key: e.target.value }))}
              placeholder="Bark Key"
              className="bg-[var(--bg-card)] border border-[var(--border)] text-white text-sm rounded px-3 py-1.5 focus:outline-none focus:border-blue-500"
            />
          ) : (
            <input
              value={form.url}
              onChange={(e) => setForm((f) => ({ ...f, url: e.target.value }))}
              placeholder="Webhook URL"
              className="bg-[var(--bg-card)] border border-[var(--border)] text-white text-sm rounded px-3 py-1.5 focus:outline-none focus:border-blue-500"
            />
          )}
          <Button onClick={handleAdd} disabled={!form.name || (!form.key && !form.url)}>
            保存
          </Button>
        </div>
      )}

      <div className="flex flex-col gap-2">
        {(configs ?? []).map((cfg: NotifyConfig) => (
          <div key={cfg.id} className="flex items-center justify-between py-2 border-b border-[var(--border)] last:border-0">
            <div>
              <span className="text-white text-sm">{cfg.name}</span>
              <span className="text-[var(--text-muted)] text-xs ml-2">{cfg.channel}</span>
              {!cfg.enabled && <span className="text-xs ml-2 text-yellow-500">已禁用</span>}
            </div>
            <div className="flex gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleTest(cfg.id)}
                disabled={testing === cfg.id}
              >
                {testing === cfg.id ? "发送中..." : "测试"}
              </Button>
              <Button variant="danger" size="sm" onClick={() => handleDelete(cfg.id)}>删除</Button>
            </div>
          </div>
        ))}
        {(configs ?? []).length === 0 && (
          <span className="text-[var(--text-muted)] text-sm">暂无通知渠道</span>
        )}
      </div>
    </section>
  );
}

// ── 通知历史 ──────────────────────────────────────────────────────────────

function NotifyLogsSection() {
  const [page, setPage] = useState(1);
  const { data } = useSWR(["notify/logs", page], () => api.getNotifyLogs(page));
  const logs = data?.items ?? [];
  const total = data?.total ?? 0;

  return (
    <section className="card p-4 sm:p-6">
      <h2 className="font-semibold text-white mb-4">通知历史</h2>
      <div className="flex flex-col gap-1 text-sm">
        {logs.map((log: NotifyLog) => (
          <div key={log.id} className="flex items-start gap-3 py-2 border-b border-[var(--border)] last:border-0">
            <span className={log.success ? "text-green-400" : "text-red-400"}>
              {log.success ? "✓" : "✗"}
            </span>
            <div className="flex-1 min-w-0">
              <p className="text-white truncate">{log.message}</p>
              <p className="text-[var(--text-muted)] text-xs mt-0.5">
                {log.symbol} · {new Date(log.sent_at).toLocaleString("zh-CN")}
              </p>
            </div>
          </div>
        ))}
        {logs.length === 0 && <span className="text-[var(--text-muted)]">暂无通知记录</span>}
      </div>
      {total > 50 && (
        <div className="flex items-center gap-2 mt-3 text-sm">
          <Button variant="ghost" size="sm" disabled={page === 1} onClick={() => setPage(page - 1)}>上一页</Button>
          <span className="text-[var(--text-muted)]">{page} / {Math.ceil(total / 50)}</span>
          <Button variant="ghost" size="sm" disabled={page >= Math.ceil(total / 50)} onClick={() => setPage(page + 1)}>下一页</Button>
        </div>
      )}
    </section>
  );
}

// ── 全局设置 ──────────────────────────────────────────────────────────────

function GlobalSettingsSection() {
  const { data: settings } = useSWR("settings", api.getSettings);
  const [form, setForm] = useState<Partial<Settings>>({});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const current = { ...(settings ?? {}), ...form } as Settings;

  async function handleSave() {
    setSaving(true);
    try {
      await api.updateSettings(form);
      mutate("settings");
      setForm({});
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="card p-4 sm:p-6">
      <h2 className="font-semibold text-white mb-4">全局参数</h2>
      <div className="flex flex-col gap-4 text-sm">
        <Row label="检测灵敏度">
          <Select
            value={current.detection_sensitivity ?? "medium"}
            onChange={(v) => setForm((f) => ({ ...f, detection_sensitivity: v }))}
            options={[
              { value: "low", label: "低（较少噪音）" },
              { value: "medium", label: "中（推荐）" },
              { value: "high", label: "高（更多形态）" },
            ]}
          />
        </Row>
        <Row label="最低置信度阈值">
          <input
            type="number" min="0" max="1" step="0.05"
            value={current.min_confidence ?? 0.5}
            onChange={(e) => setForm((f) => ({ ...f, min_confidence: parseFloat(e.target.value) }))}
            className="w-24 bg-[var(--bg)] border border-[var(--border)] text-white text-sm rounded px-2 py-1 focus:outline-none"
          />
        </Row>
        <Row label="最低线形强度阈值">
          <input
            type="number" min="0" max="1" step="0.05"
            value={current.min_strength ?? 0.3}
            onChange={(e) => setForm((f) => ({ ...f, min_strength: parseFloat(e.target.value) }))}
            className="w-24 bg-[var(--bg)] border border-[var(--border)] text-white text-sm rounded px-2 py-1 focus:outline-none"
          />
        </Row>
        <Row label="自动扫描">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={current.scan_enabled ?? true}
              onChange={(e) => setForm((f) => ({ ...f, scan_enabled: e.target.checked }))}
              className="w-4 h-4"
            />
            <span className="text-[var(--text-muted)]">启用（每小时自动扫描一次）</span>
          </label>
        </Row>
        <Row label="K 线缓存保留天数">
          <input
            type="number" min="7" max="365"
            value={current.kline_retention_days ?? 90}
            onChange={(e) => setForm((f) => ({ ...f, kline_retention_days: parseInt(e.target.value) }))}
            className="w-24 bg-[var(--bg)] border border-[var(--border)] text-white text-sm rounded px-2 py-1 focus:outline-none"
          />
        </Row>

        <div className="flex items-center gap-3 pt-2">
          <Button onClick={handleSave} disabled={saving || Object.keys(form).length === 0}>
            {saving ? "保存中..." : "保存"}
          </Button>
          {saved && <span className="text-green-400 text-sm">已保存</span>}
        </div>
      </div>
    </section>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
      <span className="text-[var(--text-muted)]">{label}</span>
      {children}
    </div>
  );
}
