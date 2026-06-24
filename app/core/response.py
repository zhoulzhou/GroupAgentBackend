"""统一 API 返回模型 - 与前端 TS ApiResponse<T> 对齐"""
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResp(BaseModel, Generic[T]):
    code: int = 0
    msg: str = "success"
    data: Optional[T] = None

    @classmethod
    def success(cls, data: Any = None, msg: str = "success") -> "ApiResp[T]":
        return cls(code=0, msg=msg, data=data)

    @classmethod
    def error(cls, code: int, msg: str, data: Any = None) -> "ApiResp[T]":
        return cls(code=code, msg=msg, data=data)


class PaginatedData(BaseModel, Generic[T]):
    page: int
    page_size: int
    total: int
    list: list[T]