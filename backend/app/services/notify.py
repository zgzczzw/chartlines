"""
通知服务：支持 Bark（iOS）和 Webhook
"""
from datetime import datetime, timedelta

import aiohttp
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import NotifyConfig, NotifyLog


async def send_notification(db: AsyncSession, symbol: str, message: str,
                             pattern_id: int = None, line_id: int = None) -> bool:
    """向所有启用的通知渠道发送消息，记录日志。"""
    result = await db.execute(select(NotifyConfig).where(NotifyConfig.enabled == True))
    configs = result.scalars().all()
    if not configs:
        return False

    success_any = False
    for cfg in configs:
        ok = await _send_one(cfg, message)
        log = NotifyLog(
            pattern_id=pattern_id,
            line_id=line_id,
            symbol=symbol,
            message=message,
            sent_at=datetime.utcnow(),
            success=ok,
        )
        db.add(log)
        if ok:
            success_any = True

    await db.commit()
    return success_any


async def _send_one(cfg: NotifyConfig, message: str) -> bool:
    try:
        if cfg.channel == "bark":
            return await _send_bark(cfg.config.get("key", ""), message)
        elif cfg.channel == "webhook":
            return await _send_webhook(cfg.config.get("url", ""), message)
    except Exception:
        return False
    return False


async def _send_bark(key: str, message: str) -> bool:
    if not key:
        return False
    url = f"https://api.day.app/{key}/{message}"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
        async with session.get(url) as resp:
            return resp.status == 200


async def _send_webhook(url: str, message: str) -> bool:
    if not url:
        return False
    payload = {"text": message, "timestamp": datetime.utcnow().isoformat()}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
        async with session.post(url, json=payload) as resp:
            return resp.status < 300


async def check_rate_limit(db: AsyncSession, symbol: str, per_hour: int = 3) -> bool:
    """检查该交易对过去 1 小时是否已达通知上限。"""
    since = datetime.utcnow() - timedelta(hours=1)
    result = await db.execute(
        select(func.count()).select_from(NotifyLog)
        .where(NotifyLog.symbol == symbol, NotifyLog.sent_at >= since, NotifyLog.success == True)
    )
    count = result.scalar()
    return count < per_hour
