"""群组模块 Pydantic 模型 - 与前端 TS Group interface 对齐"""
from pydantic import BaseModel, Field


class GroupOut(BaseModel):
    """群组输出（对齐前端 TS Group interface）"""
    group_id: str
    group_name: str
    desc: str | None = None
    create_time: int

    class Config:
        from_attributes = True


class GroupCreate(BaseModel):
    """创建群组请求"""
    group_name: str = Field(..., min_length=1, max_length=200)
    desc: str | None = Field(None, max_length=2000)


class GroupDetail(GroupOut):
    """群组详情（包含绑定 Agent 列表）"""
    bind_agents: list[dict] = []
    owner_uid: str | None = None
