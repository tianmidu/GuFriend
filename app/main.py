"""
谷友 (GuFriend) — FastAPI 应用入口
==================================

启动方式：
    uvicorn app.main:app --reload

API 文档自动生成：
    Swagger UI:  http://localhost:8000/docs
    ReDoc:       http://localhost:8000/redoc
"""

import asyncio
import sys
from contextlib import asynccontextmanager

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from scalar_fastapi import get_scalar_api_reference

from app.api.v1.auth import router as auth_router
from app.api.v1.admin import router as admin_router
from app.api.v1.crawlers import router as crawlers_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.purchase import router as purchase_router
from app.api.v1.subscriptions import router as subscriptions_router
from app.api.v1.system import router as system_router
from app.api.v1.users import router as users_router
from app.core.config import settings
from app.core.database import async_session_factory, init_db
from app.core.exceptions import AppException
from app.scheduler.tasks import stop_scheduler
from app.services.user_service import create_admin_seed
from app.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理：
    - 启动时：初始化数据库表、创建管理员种子数据
    - 关闭时：清理资源
    """
    logger.info(f"[启动] {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"       环境: {settings.APP_ENV}")
    logger.info(f"       数据库: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")

    # 开发环境自动建表（生产环境请用 Alembic 迁移）
    if settings.APP_ENV == "development":
        await init_db()
        logger.info("       数据库表已自动创建（开发模式）")

    # 管理员种子数据 — 首次启动自动创建
    async with async_session_factory() as seed_db:
        try:
            await create_admin_seed(seed_db)
            await seed_db.commit()
            logger.info("       管理员种子数据就绪")
        except Exception:
            await seed_db.rollback()

    logger.info(f"       API文档: http://{settings.HOST}:{settings.PORT}/api-docs")

    logger.info("       定时爬虫默认不自动启动；可在后台手动运行。")

    yield  # 应用运行中

    await stop_scheduler()
    logger.info(f"[关闭] {settings.APP_NAME}")


# 创建 FastAPI 应用实例 — 禁用 Swagger，使用 Scalar 现代文档
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="谷圈情报订阅与帮抢平台 — API",
    lifespan=lifespan,
    docs_url=None,  # 禁用 Swagger
    redoc_url=None,  # 禁用 ReDoc
)


# Scalar API 文档 — 现代化界面，比 Swagger 好看
@app.get("/api-docs", include_in_schema=False)
async def scalar_docs():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title=settings.APP_NAME,
    )

# CORS 中间件 — 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理器
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """将业务异常转换为标准 JSON 响应"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "status_code": exc.status_code},
    )


# ============ 注册路由 ============

app.include_router(system_router, prefix="/api/v1/system")
app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(admin_router, prefix="/api/v1/admin")
app.include_router(users_router, prefix="/api/v1/users")
app.include_router(intelligence_router, prefix="/api/v1/intelligence")
app.include_router(crawlers_router, prefix="/api/v1/crawlers")
app.include_router(subscriptions_router, prefix="/api/v1/subscriptions")
app.include_router(notifications_router, prefix="/api/v1/notifications")
app.include_router(purchase_router, prefix="/api/v1/purchase")
# app.include_router(notifications_router, prefix="/api/v1/notifications")
# app.include_router(purchase_router, prefix="/api/v1/purchase")
