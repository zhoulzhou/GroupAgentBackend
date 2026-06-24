"""研讨记录 Pydantic 模型 - 与前端 TS DiscussRecord interface 对齐"""
from pydantic import BaseModel


class DiscussRecordOut(BaseModel):
    """研讨记录输出（对齐前端 TS DiscussRecord interface）"""
    record_id: str
    group_id: str
    topic: str
    agent_list: list[str] = []
    full_chat: list[dict] = []
    summary: str = ""
    start_time: int = 0
    end_time: int = 0
    create_time: int = 0

    class Config:
        from_attributes = True