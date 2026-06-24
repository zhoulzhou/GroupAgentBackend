"""JWT 鉴权核心模块 - Token 签发与校验、密码加密"""
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import jwt, JWTError

from app.config import settings


def hash_password(password: str) -> str:
    """对密码进行 bcrypt 哈希"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码与哈希密码是否匹配"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(data: dict) -> str:
    """
    签发 JWT Token

    Args:
        data: 包含 uid, username, is_admin 的字典

    Returns:
        JWT 字符串
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def verify_token(token: str) -> dict:
    """
    校验 JWT Token 并返回载荷

    Args:
        token: JWT 字符串

    Returns:
        payload 字典 (uid, username, is_admin, exp, iat)

    Raises:
        TokenInvalidError: Token 无效或过期
    """
    from app.core.exceptions import TokenInvalidError
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenInvalidError("Token 已过期，请重新登录")
    except JWTError:
        raise TokenInvalidError("Token 无效，请重新登录")