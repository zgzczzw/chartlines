"""
多币扫描调度：APScheduler 定时任务，按 timeframe 频率扫描关注列表
"""
import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.engine.detector import analyze
from app.models import WatchList, ScanRun, SystemSetting, DetectedPattern
from app.services.market_data import get_klines
from app.services.notify import send_notification, check_rate_limit

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()
_running = False


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(_scan_all, "interval", minutes=60, id="scan_1h", replace_existing=True)
        scheduler.add_job(_cleanup_klines, "cron", hour=3, minute=0, id="cleanup", replace_existing=True)
        scheduler.start()
        logger.info("Scanner scheduler started")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)


async def _get_settings(db: AsyncSession) -> dict:
    result = await db.execute(select(SystemSetting))
    rows = result.scalars().all()
    return {r.key: r.value for r in rows}


async def run_scan_now(db: AsyncSession) -> ScanRun:
    """手动触发全量扫描，返回 ScanRun 记录。"""
    global _running
    if _running:
        raise RuntimeError("SCAN_IN_PROGRESS")
    _running = True

    scan_run = ScanRun(started_at=datetime.utcnow(), status="running")
    db.add(scan_run)
    await db.commit()
    await db.refresh(scan_run)

    asyncio.create_task(_do_scan(scan_run.id))
    return scan_run


async def _scan_all():
    async with AsyncSessionLocal() as db:
        settings = await _get_settings(db)
        if settings.get("scan_enabled", "true") != "true":
            return
        scan_run = ScanRun(started_at=datetime.utcnow(), status="running")
        db.add(scan_run)
        await db.commit()
        await db.refresh(scan_run)
        await _do_scan(scan_run.id)


async def _do_scan(scan_run_id: int):
    global _running
    try:
        async with AsyncSessionLocal() as db:
            settings = await _get_settings(db)
            params = {
                "detection_sensitivity": settings.get("detection_sensitivity", "medium"),
                "min_confidence": float(settings.get("min_confidence", "0.5")),
            }

            result = await db.execute(select(WatchList).where(WatchList.enabled == True))
            watchlist = result.scalars().all()

            total = len(watchlist)
            processed = 0
            new_patterns = 0

            # 更新总数
            await db.execute(
                update(ScanRun).where(ScanRun.id == scan_run_id).values(total_symbols=total)
            )
            await db.commit()

            for item in watchlist:
                try:
                    # 拉取 K 线
                    klines = await get_klines(db, item.symbol, item.timeframe, limit=500)

                    # 记录扫描前已有形态数量
                    before = await db.execute(
                        select(DetectedPattern).where(
                            DetectedPattern.symbol == item.symbol,
                            DetectedPattern.timeframe == item.timeframe,
                        )
                    )
                    before_count = len(before.scalars().all())

                    # 运行检测
                    result_data = await analyze(db, item.symbol, item.timeframe, klines, params)

                    # 计算新增形态
                    after_count = len(result_data.patterns)
                    new = max(0, after_count - before_count)
                    new_patterns += new

                    # 发送通知
                    if new > 0 and await check_rate_limit(db, item.symbol):
                        for pattern in result_data.patterns[-new:]:
                            msg = _format_notify(item.symbol, item.timeframe, pattern)
                            await send_notification(db, item.symbol, msg, pattern_id=pattern.id)

                    # 更新最后扫描时间
                    item.last_scanned_at = datetime.utcnow()
                    processed += 1

                except Exception as e:
                    logger.warning(f"Scan failed for {item.symbol}/{item.timeframe}: {e}")

                # 每处理一个交易对更新进度
                await db.execute(
                    update(ScanRun).where(ScanRun.id == scan_run_id).values(
                        processed=processed, new_patterns=new_patterns
                    )
                )
                await db.commit()

            # 标记完成
            await db.execute(
                update(ScanRun).where(ScanRun.id == scan_run_id).values(
                    status="completed",
                    completed_at=datetime.utcnow(),
                    processed=processed,
                    new_patterns=new_patterns,
                )
            )
            await db.commit()

    except Exception as e:
        logger.error(f"Scan run {scan_run_id} failed: {e}")
        async with AsyncSessionLocal() as db:
            await db.execute(
                update(ScanRun).where(ScanRun.id == scan_run_id).values(
                    status="failed", completed_at=datetime.utcnow()
                )
            )
            await db.commit()
    finally:
        _running = False


def _format_notify(symbol: str, timeframe: str, pattern) -> str:
    display = symbol.replace("USDT", "/USDT")
    type_names = {
        "head_shoulders": "头肩顶", "head_shoulders_inv": "头肩底",
        "double_top": "双顶", "double_bottom": "双底",
        "triangle_asc": "上升三角", "triangle_desc": "下降三角", "triangle_sym": "对称三角",
        "wedge_up": "上升楔形", "wedge_down": "下降楔形",
    }
    pname = type_names.get(pattern.pattern_type, pattern.pattern_type)
    conf = int(pattern.confidence * 100)
    msg = f"{display} {timeframe}\n检测到: {pname} (置信度 {conf}%)"
    if pattern.target_price:
        msg += f"\n目标价: {pattern.target_price:,.2f}"
    return msg


async def _cleanup_klines():
    async with AsyncSessionLocal() as db:
        settings = await _get_settings(db)
        days = int(settings.get("kline_retention_days", "90"))
        from app.services.market_data import cleanup_old_klines
        await cleanup_old_klines(db, days)
        logger.info(f"Cleaned klines older than {days} days")
