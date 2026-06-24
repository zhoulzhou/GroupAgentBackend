"""Agent 配置 Pydantic 模型 - 与前端 TS AgentConfig interface 对齐"""
from typing import Literal
from pydantic import BaseModel, Field


class AgentConfigOut(BaseModel):
    """Agent 配置输出（对齐前端 TS AgentConfig interface）"""
    agent_id: str
    name: str
    avatar: str | None = None
    system_prompt: str
    llm_provider: Literal["deepseek", "claude", "qwen", "glm", "doubao"]
    llm_model: str
    has_api_key: bool = False
    enable_web_search: bool = False
    status: bool = True
    create_time: int

    class Config:
        from_attributes = True


class AgentConfigCreate(BaseModel):
    """新增 Agent 请求"""
    name: str = Field(..., min_length=1, max_length=100)
    avatar: str | None = None
    system_prompt: str = ""
    llm_provider: Literal["deepseek", "claude", "qwen", "glm", "doubao"] = Field(...)
    llm_model: str = Field(..., min_length=1, max_length=100)
    llm_api_key: str = ""
    enable_web_search: bool = False
    status: bool = True


class AgentConfigUpdate(BaseModel):
    """编辑 Agent 请求（所有字段可选）"""
    name: str | None = Field(None, min_length=1, max_length=100)
    avatar: str | None = None
    system_prompt: str | None = None
    llm_provider: Literal["deepseek", "claude", "qwen", "glm", "doubao"] | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None
    enable_web_search: bool | None = None
    status: bool | None = None


class AgentStatusUpdate(BaseModel):
    """启用/停用 Agent 请求"""
    status: bool


class GroupAgentBindOut(BaseModel):
    """群组-Agent 绑定输出（对齐前端 TS GroupAgentBind interface）"""
    group_id: str
    agent_id: str
    agent_info: AgentConfigOut


class BindAgentRequest(BaseModel):
    """更新群组绑定 Agent 请求"""
    agent_ids: list[str] = Field(..., min_length=1, max_length=5)