from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel


# ── Kline ──────────────────────────────────────────────────────────────────

class KlineItem(BaseModel):
    time: int  # unix timestamp (seconds)
    open: float
    high: float
    low: float
    close: float
    volume: float


# ── DetectedLine ───────────────────────────────────────────────────────────

class LineOut(BaseModel):
    id: int
    symbol: str
    timeframe: str
    line_type: str
    points: list[dict]
    params: Optional[dict] = None
    strength: float
    detected_at: datetime
    updated_at: datetime
    expired: bool

    class Config:
        from_attributes = True


class LineListOut(BaseModel):
    items: list[LineOut]
    total: int
    page: int
    page_size: int


# ── DetectedPattern ────────────────────────────────────────────────────────

class PatternOut(BaseModel):
    id: int
    symbol: str
    timeframe: str
    pattern_type: str
    points: list[dict]
    target_price: Optional[float] = None
    confidence: float
    status: str
    detected_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PatternListOut(BaseModel):
    items: list[PatternOut]
    total: int
    page: int
    page_size: int


# ── Analyze ────────────────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    symbol: str
    timeframe: str = "1h"
    limit: int = 500


class AnalyzeOut(BaseModel):
    klines: list[KlineItem]
    lines: list[LineOut]
    patterns: list[PatternOut]


# ── WatchList ──────────────────────────────────────────────────────────────

class WatchListIn(BaseModel):
    symbol: str
    timeframe: str = "1h"


class WatchListOut(BaseModel):
    id: int
    symbol: str
    timeframe: str
    enabled: bool
    created_at: datetime
    last_scanned_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── ScanRun ────────────────────────────────────────────────────────────────

class ScanRunOut(BaseModel):
    id: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_symbols: int
    processed: int
    new_patterns: int
    status: str

    class Config:
        from_attributes = True


# ── NotifyConfig ───────────────────────────────────────────────────────────

class NotifyConfigIn(BaseModel):
    channel: str  # bark | webhook
    name: str
    config: dict
    enabled: bool = True


class NotifyConfigOut(BaseModel):
    id: int
    channel: str
    name: str
    config: dict
    enabled: bool

    class Config:
        from_attributes = True


# ── NotifyLog ──────────────────────────────────────────────────────────────

class NotifyLogOut(BaseModel):
    id: int
    pattern_id: Optional[int] = None
    line_id: Optional[int] = None
    symbol: str
    message: str
    sent_at: datetime
    success: bool

    class Config:
        from_attributes = True


class NotifyLogListOut(BaseModel):
    items: list[NotifyLogOut]
    total: int
    page: int
    page_size: int


# ── Settings ───────────────────────────────────────────────────────────────

class SettingsOut(BaseModel):
    detection_sensitivity: str
    min_confidence: float
    min_strength: float
    scan_enabled: bool
    kline_retention_days: int


class SettingsIn(BaseModel):
    detection_sensitivity: Optional[str] = None
    min_confidence: Optional[float] = None
    min_strength: Optional[float] = None
    scan_enabled: Optional[bool] = None
    kline_retention_days: Optional[int] = None


# ── Error ──────────────────────────────────────────────────────────────────

class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorOut(BaseModel):
    error: ErrorDetail
