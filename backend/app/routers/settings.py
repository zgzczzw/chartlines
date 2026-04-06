from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SystemSetting, DEFAULT_SETTINGS
from app.schemas import SettingsOut, SettingsIn

router = APIRouter(prefix="/api", tags=["settings"])


async def _load_settings(db: AsyncSession) -> dict:
    result = await db.execute(select(SystemSetting))
    stored = {r.key: r.value for r in result.scalars().all()}
    # 合并默认值
    merged = {**DEFAULT_SETTINGS, **stored}
    return merged


@router.get("/settings", response_model=SettingsOut)
async def get_settings(db: AsyncSession = Depends(get_db)):
    s = await _load_settings(db)
    return SettingsOut(
        detection_sensitivity=s["detection_sensitivity"],
        min_confidence=float(s["min_confidence"]),
        min_strength=float(s["min_strength"]),
        scan_enabled=s["scan_enabled"] == "true",
        kline_retention_days=int(s["kline_retention_days"]),
    )


@router.put("/settings", response_model=SettingsOut)
async def update_settings(body: SettingsIn, db: AsyncSession = Depends(get_db)):
    updates = {}
    if body.detection_sensitivity is not None:
        updates["detection_sensitivity"] = body.detection_sensitivity
    if body.min_confidence is not None:
        updates["min_confidence"] = str(body.min_confidence)
    if body.min_strength is not None:
        updates["min_strength"] = str(body.min_strength)
    if body.scan_enabled is not None:
        updates["scan_enabled"] = "true" if body.scan_enabled else "false"
    if body.kline_retention_days is not None:
        updates["kline_retention_days"] = str(body.kline_retention_days)

    for k, v in updates.items():
        result = await db.execute(select(SystemSetting).where(SystemSetting.key == k))
        setting = result.scalar_one_or_none()
        if setting:
            setting.value = v
        else:
            db.add(SystemSetting(key=k, value=v))

    await db.commit()
    return await get_settings(db)
