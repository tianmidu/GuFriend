"""
系统接口 — 健康检查
"""

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from fastapi import Depends

router = APIRouter(tags=["系统"])


@router.get("/health", summary="健康检查")
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    检查服务是否正常运行，包括：
    - API 服务状态
    - 数据库连接状态
    """
    # 测试数据库连接
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database": db_status,
    }
