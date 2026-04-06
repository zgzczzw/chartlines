export interface KlineItem {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface LinePoint {
  time: number;
  price: number;
  label?: string;
}

export interface DetectedLine {
  id: number;
  symbol: string;
  timeframe: string;
  line_type: string;
  points: LinePoint[];
  params?: Record<string, unknown>;
  strength: number;
  detected_at: string;
  updated_at: string;
  expired: boolean;
}

export interface DetectedPattern {
  id: number;
  symbol: string;
  timeframe: string;
  pattern_type: string;
  points: LinePoint[];
  target_price?: number;
  confidence: number;
  status: string;
  detected_at: string;
  updated_at: string;
}

export interface AnalyzeResult {
  klines: KlineItem[];
  lines: DetectedLine[];
  patterns: DetectedPattern[];
}

export interface WatchListItem {
  id: number;
  symbol: string;
  timeframe: string;
  enabled: boolean;
  created_at: string;
  last_scanned_at?: string;
}

export interface ScanRun {
  id: number;
  started_at: string;
  completed_at?: string;
  total_symbols: number;
  processed: number;
  new_patterns: number;
  status: string;
}

export interface NotifyConfig {
  id: number;
  channel: string;
  name: string;
  config: Record<string, string>;
  enabled: boolean;
}

export interface NotifyLog {
  id: number;
  pattern_id?: number;
  line_id?: number;
  symbol: string;
  message: string;
  sent_at: string;
  success: boolean;
}

export interface PagedResult<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Settings {
  detection_sensitivity: string;
  min_confidence: number;
  min_strength: number;
  scan_enabled: boolean;
  kline_retention_days: number;
}

const BASE = "/api";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
    throw new Error(err?.error?.message ?? res.statusText);
  }
  return res.json();
}

export const api = {
  analyze(symbol: string, timeframe: string, limit = 500): Promise<AnalyzeResult> {
    return request(`${BASE}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol, timeframe, limit }),
    });
  },

  getLines(symbol: string, timeframe: string, params?: Record<string, string>): Promise<PagedResult<DetectedLine>> {
    const q = new URLSearchParams({ timeframe, ...params }).toString();
    return request(`${BASE}/lines/${symbol}?${q}`);
  },

  getPatterns(symbol: string, timeframe: string, params?: Record<string, string>): Promise<PagedResult<DetectedPattern>> {
    const q = new URLSearchParams({ timeframe, ...params }).toString();
    return request(`${BASE}/patterns/${symbol}?${q}`);
  },

  searchSymbols(query: string): Promise<{ items: string[] }> {
    return request(`${BASE}/market/symbols?query=${query}`);
  },

  getWatchlist(): Promise<WatchListItem[]> {
    return request(`${BASE}/watchlist`);
  },

  addWatchlist(symbol: string, timeframe: string): Promise<WatchListItem> {
    return request(`${BASE}/watchlist`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol, timeframe }),
    });
  },

  deleteWatchlist(id: number): Promise<void> {
    return request(`${BASE}/watchlist/${id}`, { method: "DELETE" });
  },

  runScan(): Promise<ScanRun> {
    return request(`${BASE}/scanner/run`, { method: "POST" });
  },

  scanStatus(): Promise<ScanRun> {
    return request(`${BASE}/scanner/status`);
  },

  scanResults(params?: Record<string, string>): Promise<PagedResult<DetectedPattern>> {
    const q = new URLSearchParams(params).toString();
    return request(`${BASE}/scanner/results?${q}`);
  },

  getNotifyConfigs(): Promise<NotifyConfig[]> {
    return request(`${BASE}/notify/configs`);
  },

  createNotifyConfig(body: Omit<NotifyConfig, "id">): Promise<NotifyConfig> {
    return request(`${BASE}/notify/configs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  updateNotifyConfig(id: number, body: Omit<NotifyConfig, "id">): Promise<NotifyConfig> {
    return request(`${BASE}/notify/configs/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  deleteNotifyConfig(id: number): Promise<void> {
    return request(`${BASE}/notify/configs/${id}`, { method: "DELETE" });
  },

  testNotify(id: number): Promise<{ success: boolean }> {
    return request(`${BASE}/notify/test/${id}`, { method: "POST" });
  },

  getNotifyLogs(page = 1): Promise<PagedResult<NotifyLog>> {
    return request(`${BASE}/notify/logs?page=${page}&page_size=50`);
  },

  getSettings(): Promise<Settings> {
    return request(`${BASE}/settings`);
  },

  updateSettings(body: Partial<Settings>): Promise<Settings> {
    return request(`${BASE}/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },
};
