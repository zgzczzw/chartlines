from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import init_db
from app.engine.scanner import start_scheduler, stop_scheduler
from app.models import DEFAULT_SETTINGS, SystemSetting
from app.routers import analysis, market, scanner, notify, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动
    await init_db()
    await _init_default_settings()
    start_scheduler()
    yield
    # 关闭
    stop_scheduler()


async def _init_default_settings():
    from app.database import AsyncSessionLocal
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        for k, v in DEFAULT_SETTINGS.items():
            result = await db.execute(select(SystemSetting).where(SystemSetting.key == k))
            if not result.scalar_one_or_none():
                db.add(SystemSetting(key=k, value=v))
        await db.commit()


app = FastAPI(title="ChartLines API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis.router)
app.include_router(market.router)
app.include_router(scanner.router)
app.include_router(notify.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
    )
