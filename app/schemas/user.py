"""用户模块 Pydantic 模型 - 与前端 TS User interface 对齐"""
from pydantic import BaseModel, Field


class UserOut(BaseModel):
    """用户输出（对齐前端 TS User interface）"""
    uid: str
    username: str
    avatar: str | None = None
    is_admin: bool = False
    create_time: int

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=255)


class LoginResponse(BaseModel):
    """登录响应"""
    token: str
    user: UserOut