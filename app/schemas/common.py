"""通用 Pydantic 模型 - 与前端 TS 对齐"""
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResp(BaseModel, Generic[T]):
    """统一 API 返回模型"""
    code: int = 0
    msg: str = "success"
    data: Optional[T] = None


class PaginatedData(BaseModel, Generic[T]):
    """分页数据模型"""
    page: int
    page_size: int
    total: int
    list: list[T]