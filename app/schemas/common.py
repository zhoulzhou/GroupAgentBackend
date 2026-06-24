"""通用 Pydantic 模型 - 与前端 TS 对齐（重新导出统一响应模型）"""
from app.core.response import ApiResp, PaginatedData  # noqa: F401

__all__ = ["ApiResp", "PaginatedData"]