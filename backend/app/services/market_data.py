"""
Binance K 线获取 + 本地 SQLite 缓存
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional

import aiohttp
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models import KlineData

BINANCE_BASE = "https://api.binance.com"

VALID_TIMEFRAMES = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"}


async def fetch_klines_from_binance(symbol: str, timeframe: str, limit: int = 500) -> list[dict]:
    url = f"{BINANCE_BASE}/api/v3/klines"
    params = {"symbol": symbol.upper(), "interval": timeframe, "limit": limit}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        async with session.get(url, params=params) as resp:
            if resp.status == 429:
                raise RuntimeError("BINANCE_RATE_LIMIT")
            if resp.status != 200:
                text = await resp.text()
                if "Invalid symbol" in text:
                    raise ValueError("INVALID_SYMBOL")
                raise RuntimeError(f"BINANCE_ERROR:{resp.status}")
            data = await resp.json()
    return [
        {
            "open_time": datetime.fromtimestamp(row[0] / 1000, tz=timezone.utc).replace(tzinfo=None),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
        }
        for row in data
    ]


async def upsert_klines(db: AsyncSession, symbol: str, timeframe: str, klines: list[dict]):
    if not klines:
        return
    stmt = sqlite_insert(KlineData).values([
        {"symbol": symbol, "timeframe": timeframe, **k} for k in klines
    ])
    stmt = stmt.on_conflict_do_update(
        index_elements=["symbol", "timeframe", "open_time"],
        set_={"open": stmt.excluded.open, "high": stmt.excluded.high,
              "low": stmt.excluded.low, "close": stmt.excluded.close,
              "volume": stmt.excluded.volume},
    )
    await db.execute(stmt)
    await db.commit()


async def get_klines(db: AsyncSession, symbol: str, timeframe: str, limit: int = 500) -> list[dict]:
    """拉取最新 K 线，upsert 缓存后返回。"""
    if timeframe not in VALID_TIMEFRAMES:
        raise ValueError("INVALID_TIMEFRAME")

    raw = await fetch_klines_from_binance(symbol, timeframe, limit)
    await upsert_klines(db, symbol, timeframe, raw)
    return raw


async def get_cached_klines(db: AsyncSession, symbol: str, timeframe: str, limit: int = 500) -> list[dict]:
    """仅读缓存，不请求 Binance（供扫描器使用）。"""
    result = await db.execute(
        select(KlineData)
        .where(KlineData.symbol == symbol, KlineData.timeframe == timeframe)
        .order_by(KlineData.open_time.desc())
        .limit(limit)
    )
    rows = result.scalars().all()
    rows = list(reversed(rows))
    return [
        {
            "open_time": r.open_time,
            "open": r.open, "high": r.high, "low": r.low, "close": r.close, "volume": r.volume
        }
        for r in rows
    ]


async def cleanup_old_klines(db: AsyncSession, retention_days: int = 90):
    """清理超过保留天数的 K 线缓存。"""
    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(days=retention_days)
    await db.execute(delete(KlineData).where(KlineData.open_time < cutoff))
    await db.commit()


async def search_symbols(query: str, limit: int = 20) -> list[str]:
    """从 Binance 搜索 USDT 交易对。"""
    url = f"{BINANCE_BASE}/api/v3/exchangeInfo"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        async with session.get(url) as resp:
            data = await resp.json()
    symbols = [
        s["symbol"] for s in data.get("symbols", [])
        if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"
        and query.upper() in s["symbol"]
    ]
    return symbols[:limit]
