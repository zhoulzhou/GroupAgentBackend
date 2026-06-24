"""ORM 基类定义"""
import uuid
import time
from datetime import datetime

from sqlalchemy import String, BigInteger, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UUIDMixin:
    """UUID 主键混入类"""
    uid: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )


class TimestampMixin:
    """时间戳混入类 - 使用 int 毫秒时间戳"""
    create_time: Mapped[int] = mapped_column(
        BigInteger,
        default=lambda: int(time.time() * 1000),
        server_default=text("UNIX_TIMESTAMP() * 1000"),
    )
    update_time: Mapped[int] = mapped_column(
        BigInteger,
        default=lambda: int(time.time() * 1000),
        server_default=text("UNIX_TIMESTAMP() * 1000"),
    )
