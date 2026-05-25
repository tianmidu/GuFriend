"""
数据库连接管理
--------------
支持 SQLite（开发环境）和 PostgreSQL（生产环境）双模式。
通过 .env 中的 DATABASE_URL 自动切换，无需改代码。

SQLite 模式：sqlite+aiosqlite:///./gufriend.db
PostgreSQL 模式：postgresql+asyncpg://user:password@localhost:5432/gufriend
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# 创建异步数据库引擎
# SQLite 需要 check_same_thread=False，PostgreSQL 不需要
if settings.is_sqlite:
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,  # 开发环境打印 SQL，便于调试
        connect_args={"check_same_thread": False},  # SQLite 异步必需
    )
else:
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_size=10,  # PostgreSQL 连接池
        max_overflow=20,
    )

# 异步会话工厂 — 每次请求创建一个新会话
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # 提交后不使对象过期，便于在视图层访问
)


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类 — 所有 ORM 模型继承此类"""
    pass


async def get_db() -> AsyncSession:
    """
    获取数据库会话（FastAPI 依赖注入用）

    用法：
        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """
    初始化数据库 — 创建所有表

    在应用启动时调用。生产环境应该用 Alembic 迁移代替此方法。
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
