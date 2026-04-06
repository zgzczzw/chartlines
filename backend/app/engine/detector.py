"""
检测总调度：依次调用所有检测器，合并结果并 upsert 数据库
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.engine.lines.support_resistance import SupportResistanceDetector
from app.engine.lines.trendline import TrendlineDetector
from app.engine.lines.channel import ChannelDetector
from app.engine.lines.fibonacci import FibonacciDetector
from app.engine.lines.patterns import PatternRecognizer
from app.models import DetectedLine, DetectedPattern
from app.schemas import AnalyzeOut, KlineItem


LINE_DETECTORS = [
    SupportResistanceDetector(),
    TrendlineDetector(),
    ChannelDetector(),
    FibonacciDetector(),
]
PATTERN_DETECTORS = [
    PatternRecognizer(),
]


async def analyze(
    db: AsyncSession,
    symbol: str,
    timeframe: str,
    klines: list[dict],
    params: dict,
) -> AnalyzeOut:
    """
    klines: 已从 Binance 拉取并缓存好的 K 线列表（dict，含 open_time/open/high/low/close/volume）
    """
    from app.engine.utils import kline_to_timestamp

    # 1. 运行所有线形检测器
    detected_lines: list[DetectedLine] = []
    for detector in LINE_DETECTORS:
        try:
            lines = detector.detect(klines, params)
            for line in lines:
                line.symbol = symbol
                line.timeframe = timeframe
            detected_lines.extend(lines)
        except Exception:
            pass

    # 2. 运行所有形态检测器
    detected_patterns: list[DetectedPattern] = []
    for detector in PATTERN_DETECTORS:
        try:
            patterns = detector.detect(klines, params)
            for p in patterns:
                p.symbol = symbol
                p.timeframe = timeframe
            detected_patterns.extend(patterns)
        except Exception:
            pass

    # 3. upsert 线形
    saved_lines = await _upsert_lines(db, detected_lines)

    # 4. upsert 形态（简单插入，不做严格去重）
    saved_patterns = await _upsert_patterns(db, symbol, timeframe, detected_patterns)

    # 5. 组装返回
    kline_items = [
        KlineItem(
            time=kline_to_timestamp(k),
            open=k["open"], high=k["high"], low=k["low"],
            close=k["close"], volume=k["volume"],
        )
        for k in klines
    ]

    return AnalyzeOut(klines=kline_items, lines=saved_lines, patterns=saved_patterns)


async def _upsert_lines(db: AsyncSession, lines: list[DetectedLine]) -> list[DetectedLine]:
    if not lines:
        return []

    for line in lines:
        # 查询已存在的记录
        result = await db.execute(
            select(DetectedLine).where(
                DetectedLine.symbol == line.symbol,
                DetectedLine.timeframe == line.timeframe,
                DetectedLine.line_type == line.line_type,
                DetectedLine.points_hash == line.points_hash,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.strength = line.strength
            existing.updated_at = datetime.utcnow()
        else:
            db.add(line)

    await db.commit()

    # 重新查询最新结果
    result = await db.execute(
        select(DetectedLine).where(
            DetectedLine.symbol == lines[0].symbol,
            DetectedLine.timeframe == lines[0].timeframe,
            DetectedLine.expired == False,
        )
    )
    return list(result.scalars().all())


async def _upsert_patterns(db: AsyncSession, symbol: str, timeframe: str,
                            patterns: list[DetectedPattern]) -> list[DetectedPattern]:
    if not patterns:
        # 返回已有的形态
        result = await db.execute(
            select(DetectedPattern).where(
                DetectedPattern.symbol == symbol,
                DetectedPattern.timeframe == timeframe,
            ).order_by(DetectedPattern.detected_at.desc()).limit(50)
        )
        return list(result.scalars().all())

    for pattern in patterns:
        # 简单去重：同类型形态，关键点相近
        result = await db.execute(
            select(DetectedPattern).where(
                DetectedPattern.symbol == symbol,
                DetectedPattern.timeframe == timeframe,
                DetectedPattern.pattern_type == pattern.pattern_type,
                DetectedPattern.status.in_(["forming", "completed"]),
            ).order_by(DetectedPattern.detected_at.desc()).limit(1)
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.confidence = pattern.confidence
            existing.updated_at = datetime.utcnow()
            if pattern.target_price:
                existing.target_price = pattern.target_price
        else:
            db.add(pattern)

    await db.commit()

    result = await db.execute(
        select(DetectedPattern).where(
            DetectedPattern.symbol == symbol,
            DetectedPattern.timeframe == timeframe,
        ).order_by(DetectedPattern.detected_at.desc()).limit(50)
    )
    return list(result.scalars().all())
