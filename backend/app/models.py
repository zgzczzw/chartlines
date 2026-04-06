from datetime import datetime
from sqlalchemy import (
    Integer, String, Float, Boolean, DateTime, JSON, Text,
    UniqueConstraint, ForeignKey, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class KlineData(Base):
    __tablename__ = "kline_data"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    timeframe: Mapped[str] = mapped_column(String, primary_key=True)
    open_time: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[float] = mapped_column(Float)


class DetectedLine(Base):
    __tablename__ = "detected_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False, index=True)
    timeframe: Mapped[str] = mapped_column(String, nullable=False)
    line_type: Mapped[str] = mapped_column(String, nullable=False)
    points: Mapped[dict] = mapped_column(JSON, nullable=False)
    params: Mapped[dict] = mapped_column(JSON, nullable=True)
    strength: Mapped[float] = mapped_column(Float, default=0.0)
    points_hash: Mapped[str] = mapped_column(String, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expired: Mapped[bool] = mapped_column(Boolean, default=False)

    notify_logs: Mapped[list["NotifyLog"]] = relationship("NotifyLog", back_populates="line", foreign_keys="NotifyLog.line_id")

    __table_args__ = (
        UniqueConstraint("symbol", "timeframe", "line_type", "points_hash", name="uq_line"),
        Index("ix_line_symbol_tf", "symbol", "timeframe"),
    )


class DetectedPattern(Base):
    __tablename__ = "detected_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False, index=True)
    timeframe: Mapped[str] = mapped_column(String, nullable=False)
    pattern_type: Mapped[str] = mapped_column(String, nullable=False)
    points: Mapped[dict] = mapped_column(JSON, nullable=False)
    target_price: Mapped[float] = mapped_column(Float, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String, default="forming")  # forming, completed, triggered, failed
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    notify_logs: Mapped[list["NotifyLog"]] = relationship("NotifyLog", back_populates="pattern", foreign_keys="NotifyLog.pattern_id")

    __table_args__ = (
        Index("ix_pattern_symbol_tf", "symbol", "timeframe"),
    )


class WatchList(Base):
    __tablename__ = "watchlist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False)
    timeframe: Mapped[str] = mapped_column(String, default="1h")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_scanned_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("symbol", "timeframe", name="uq_watchlist"),
    )


class ScanRun(Base):
    __tablename__ = "scan_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    total_symbols: Mapped[int] = mapped_column(Integer, default=0)
    processed: Mapped[int] = mapped_column(Integer, default=0)
    new_patterns: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String, default="running")  # running, completed, failed


class NotifyConfig(Base):
    __tablename__ = "notify_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel: Mapped[str] = mapped_column(String, nullable=False)  # bark, webhook
    name: Mapped[str] = mapped_column(String, nullable=False)
    config: Mapped[dict] = mapped_column(JSON, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class NotifyLog(Base):
    __tablename__ = "notify_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pattern_id: Mapped[int] = mapped_column(Integer, ForeignKey("detected_patterns.id", ondelete="SET NULL"), nullable=True)
    line_id: Mapped[int] = mapped_column(Integer, ForeignKey("detected_lines.id", ondelete="SET NULL"), nullable=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    success: Mapped[bool] = mapped_column(Boolean, default=True)

    pattern: Mapped["DetectedPattern"] = relationship("DetectedPattern", back_populates="notify_logs", foreign_keys=[pattern_id])
    line: Mapped["DetectedLine"] = relationship("DetectedLine", back_populates="notify_logs", foreign_keys=[line_id])


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


DEFAULT_SETTINGS = {
    "detection_sensitivity": "medium",
    "min_confidence": "0.5",
    "min_strength": "0.3",
    "scan_enabled": "true",
    "kline_retention_days": "90",
}
