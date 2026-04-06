from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import KlineItem
from app.services.market_data import get_klines, search_symbols, VALID_TIMEFRAMES
from app.engine.utils import kline_to_timestamp

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/klines/{symbol}")
async def klines(
    symbol: str,
    timeframe: str = Query("1h"),
    limit: int = Query(500, ge=10, le=1000),
    db: AsyncSession = Depends(get_db),
):
    if timeframe not in VALID_TIMEFRAMES:
        raise HTTPException(400, detail={"code": "INVALID_TIMEFRAME", "message": f"不支持的时间周期: {timeframe}"})
    try:
        raw = await get_klines(db, symbol.upper(), timeframe, limit)
    except ValueError as e:
        raise HTTPException(400, detail={"code": str(e), "message": f"无效交易对: {symbol}"})
    except RuntimeError as e:
        code = str(e).split(":")[0]
        raise HTTPException(502, detail={"code": code, "message": str(e)})

    return [
        KlineItem(
            time=kline_to_timestamp(k),
            open=k["open"], high=k["high"], low=k["low"],
            close=k["close"], volume=k["volume"],
        )
        for k in raw
    ]


@router.get("/symbols")
async def symbols(query: str = Query("BTC")):
    try:
        result = await search_symbols(query)
        return {"items": result}
    except Exception:
        return {"items": []}
