"""用户业务逻辑层"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.core.exceptions import TokenInvalidError
from app.models.user import User


async def authenticate(db: AsyncSession, username: str, password: str) -> User:
    """验证用户凭据"""
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise TokenInvalidError("用户名或密码错误")

    return user


async def get_user_by_uid(db: AsyncSession, uid: str) -> User | None:
    """根据 UID 查询用户"""
    result = await db.execute(select(User).where(User.uid == uid))
    return result.scalar_one_or_none()