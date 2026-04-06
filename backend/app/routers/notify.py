from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import NotifyConfig, NotifyLog
from app.schemas import NotifyConfigIn, NotifyConfigOut, NotifyLogListOut
from app.services.notify import _send_one

router = APIRouter(prefix="/api/notify", tags=["notify"])


@router.get("/configs", response_model=list[NotifyConfigOut])
async def list_configs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(NotifyConfig))
    return list(result.scalars().all())


@router.post("/configs", response_model=NotifyConfigOut, status_code=201)
async def create_config(body: NotifyConfigIn, db: AsyncSession = Depends(get_db)):
    if body.channel not in ("bark", "webhook"):
        raise HTTPException(400, detail={"code": "INVALID_CHANNEL", "message": "channel 必须为 bark 或 webhook"})
    cfg = NotifyConfig(**body.model_dump())
    db.add(cfg)
    await db.commit()
    await db.refresh(cfg)
    return cfg


@router.put("/configs/{cfg_id}", response_model=NotifyConfigOut)
async def update_config(cfg_id: int, body: NotifyConfigIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(NotifyConfig).where(NotifyConfig.id == cfg_id))
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "通知配置不存在"})
    for k, v in body.model_dump().items():
        setattr(cfg, k, v)
    await db.commit()
    await db.refresh(cfg)
    return cfg


@router.delete("/configs/{cfg_id}", status_code=204)
async def delete_config(cfg_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(NotifyConfig).where(NotifyConfig.id == cfg_id))
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "通知配置不存在"})
    await db.delete(cfg)
    await db.commit()


@router.post("/test/{cfg_id}")
async def test_notify(cfg_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(NotifyConfig).where(NotifyConfig.id == cfg_id))
    cfg = result.scalar_one_or_none()
    if not cfg:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "通知配置不存在"})
    ok = await _send_one(cfg, "ChartLines 测试通知 — 配置正常")
    return {"success": ok}


@router.get("/logs", response_model=NotifyLogListOut)
async def list_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count()).select_from(NotifyLog))).scalar()
    items = (await db.execute(
        select(NotifyLog).order_by(NotifyLog.sent_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return NotifyLogListOut(items=list(items), total=total, page=page, page_size=page_size)
