"""FastAPI 依赖注入"""
from typing import AsyncGenerator, Optional

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from loguru import logger

from app.config import settings
from app.core.exceptions import TokenInvalidError

# 创建异步数据库引擎
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库 Session（不自动 commit，由业务层显式控制）"""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    """从 JWT Token 解析当前用户（依赖注入）"""
    if not authorization or not authorization.startswith("Bearer "):
        raise TokenInvalidError("未提供有效的认证 Token")

    token = authorization.removeprefix("Bearer ").strip()
    from app.core.security import verify_token
    payload = verify_token(token)

    uid = payload.get("uid")
    if not uid:
        raise TokenInvalidError("Token 载荷无效")

    from app.models.user import User
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.uid == uid))
    user = result.scalar_one_or_none()
    if not user:
        raise TokenInvalidError("用户不存在")

    return user