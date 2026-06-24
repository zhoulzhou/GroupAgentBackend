"""用户业务逻辑层"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password, hash_password
from app.core.exceptions import TokenInvalidError, ParamValidationError
from app.models.user import User


async def create_user(db: AsyncSession, username: str, password: str) -> User:
    """创建新用户：检查用户名是否已存在，hash 密码后创建"""
    result = await db.execute(select(User).where(User.username == username))
    if result.scalar_one_or_none():
        raise ParamValidationError("用户名已存在")

    user = User(
        username=username,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, username: str, password: str) -> User:
    """验证用户凭据"""
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise TokenInvalidError("用户名或密码错误")

    if not getattr(user, "status", True):
        raise TokenInvalidError("用户已被禁用，请联系管理员")

    return user


async def get_user_by_uid(db: AsyncSession, uid: str) -> User | None:
    """根据 UID 查询用户"""
    result = await db.execute(select(User).where(User.uid == uid))
    return result.scalar_one_or_none()
