from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

from app.database import get_db
from app.engine.scanner import run_scan_now, _running
from app.models import WatchList, ScanRun, DetectedPattern
from app.schemas import WatchListIn, WatchListOut, ScanRunOut, PatternListOut

router = APIRouter(prefix="/api", tags=["scanner"])


@router.get("/watchlist", response_model=list[WatchListOut])
async def list_watchlist(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WatchList).order_by(WatchList.created_at))
    return list(result.scalars().all())


@router.post("/watchlist", response_model=WatchListOut, status_code=201)
async def add_watchlist(item: WatchListIn, db: AsyncSession = Depends(get_db)):
    # 检查重复
    existing = await db.execute(
        select(WatchList).where(WatchList.symbol == item.symbol.upper(), WatchList.timeframe == item.timeframe)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(409, detail={"code": "DUPLICATE", "message": "该交易对和周期已在关注列表中"})
    wl = WatchList(symbol=item.symbol.upper(), timeframe=item.timeframe)
    db.add(wl)
    await db.commit()
    await db.refresh(wl)
    return wl


@router.delete("/watchlist/{item_id}", status_code=204)
async def delete_watchlist(item_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WatchList).where(WatchList.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "关注列表项不存在"})
    await db.delete(item)
    await db.commit()


@router.post("/scanner/run", response_model=ScanRunOut, status_code=202)
async def trigger_scan(db: AsyncSession = Depends(get_db)):
    try:
        scan_run = await run_scan_now(db)
        return scan_run
    except RuntimeError:
        raise HTTPException(409, detail={"code": "SCAN_IN_PROGRESS", "message": "已有扫描任务在运行"})


@router.get("/scanner/status", response_model=ScanRunOut)
async def scan_status(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ScanRun).order_by(ScanRun.started_at.desc()).limit(1))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "暂无扫描记录"})
    return run


@router.get("/scanner/results", response_model=PatternListOut)
async def scanner_results(
    type: str = Query(None),
    min_confidence: float = Query(0.0),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = select(DetectedPattern).where(DetectedPattern.confidence >= min_confidence)
    if type:
        types = [t.strip() for t in type.split(",")]
        query = query.where(DetectedPattern.pattern_type.in_(types))

    total_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(total_q)).scalar()

    query = query.order_by(DetectedPattern.detected_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(query)).scalars().all()

    return PatternListOut(items=list(items), total=total, page=page, page_size=page_size)
