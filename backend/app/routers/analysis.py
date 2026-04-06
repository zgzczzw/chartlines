from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.engine.detector import analyze
from app.models import DetectedLine, DetectedPattern, SystemSetting
from app.schemas import AnalyzeRequest, AnalyzeOut, LineListOut, PatternListOut
from app.services.market_data import get_klines

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze", response_model=AnalyzeOut)
async def run_analyze(req: AnalyzeRequest, db: AsyncSession = Depends(get_db)):
    try:
        klines = await get_klines(db, req.symbol, req.timeframe, req.limit)
    except ValueError as e:
        raise HTTPException(400, detail={"code": str(e), "message": f"无效参数: {e}"})
    except RuntimeError as e:
        code = str(e).split(":")[0]
        raise HTTPException(502, detail={"code": code, "message": str(e)})

    # 获取全局参数
    result = await db.execute(select(SystemSetting))
    settings = {r.key: r.value for r in result.scalars().all()}
    params = {
        "detection_sensitivity": settings.get("detection_sensitivity", "medium"),
        "min_strength": float(settings.get("min_strength", "0.3")),
        "min_confidence": float(settings.get("min_confidence", "0.5")),
    }

    return await analyze(db, req.symbol, req.timeframe, klines, params)


@router.get("/lines/{symbol}", response_model=LineListOut)
async def get_lines(
    symbol: str,
    timeframe: str = Query("1h"),
    type: str = Query(None),
    min_strength: float = Query(0.0),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = select(DetectedLine).where(
        DetectedLine.symbol == symbol.upper(),
        DetectedLine.timeframe == timeframe,
        DetectedLine.expired == False,
        DetectedLine.strength >= min_strength,
    )
    if type:
        types = [t.strip() for t in type.split(",")]
        query = query.where(DetectedLine.line_type.in_(types))

    total_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(total_q)).scalar()

    query = query.offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(query)).scalars().all()

    return LineListOut(items=list(items), total=total, page=page, page_size=page_size)


@router.get("/patterns/{symbol}", response_model=PatternListOut)
async def get_patterns(
    symbol: str,
    timeframe: str = Query("1h"),
    type: str = Query(None),
    status: str = Query(None),
    min_confidence: float = Query(0.0),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = select(DetectedPattern).where(
        DetectedPattern.symbol == symbol.upper(),
        DetectedPattern.timeframe == timeframe,
        DetectedPattern.confidence >= min_confidence,
    )
    if type:
        types = [t.strip() for t in type.split(",")]
        query = query.where(DetectedPattern.pattern_type.in_(types))
    if status:
        statuses = [s.strip() for s in status.split(",")]
        query = query.where(DetectedPattern.status.in_(statuses))

    total_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(total_q)).scalar()

    query = query.order_by(DetectedPattern.detected_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(query)).scalars().all()

    return PatternListOut(items=list(items), total=total, page=page, page_size=page_size)
