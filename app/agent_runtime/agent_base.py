"""Agent 基础执行单元 - 加载配置、构建上下文、调用 LLM"""
from loguru import logger

from app.agent_runtime.llm_adapter import LLMAdapter
from app.agent_runtime.web_search import WebSearchTool
from app.agent_runtime.doc_parser import DocParser


class AgentBase:
    """Agent 基础执行类"""

    def __init__(self):
        self.search_tool = WebSearchTool()
        self.doc_parser = DocParser()

    async def execute(
        self,
        agent_config: dict,
        context_messages: list[dict],
        attachments: list[str] | None = None,
    ) -> str:
        """
        执行 Agent 发言

        Args:
            agent_config: Agent 配置字典
                {
                    "agent_id": str,
                    "name": str,
                    "system_prompt": str,
                    "llm_provider": str,
                    "llm_model": str,
                    "llm_api_key": str,
                    "enable_web_search": bool,
                }
            context_messages: 对话上下文消息列表
                [{"role": "user/assistant", "content": "..."}]
            attachments: 附件 URL 列表

        Returns:
            Agent 生成的发言文本
        """
        # 构建上下文
        full_context = await self.build_context(
            system_prompt=agent_config["system_prompt"],
            context_messages=context_messages,
            attachments=attachments or [],
            enable_web_search=agent_config.get("enable_web_search", False),
        )

        # 调用 LLM
        adapter = LLMAdapter(
            model_provider=agent_config["llm_provider"],
            model_name=agent_config["llm_model"],
            api_key=agent_config["llm_api_key"],
        )

        result = await adapter.chat(
            system_prompt=agent_config["system_prompt"],
            messages=full_context,
        )

        return result["content"]

    async def build_context(
        self,
        system_prompt: str,
        context_messages: list[dict],
        attachments: list[str],
        enable_web_search: bool,
    ) -> list[dict]:
        """
        构建 LLM 对话上下文

        Args:
            system_prompt: 系统人设 Prompt
            context_messages: 对话历史
            attachments: 附件列表
            enable_web_search: 是否启用联网搜索

        Returns:
            构建后的消息列表
        """
        messages = []

        # 处理附件（PDF 解析）
        for url in attachments:
            if url.lower().endswith(".pdf"):
                text = await self.doc_parser.parse_pdf_from_url(url)
                if text:
                    messages.append({
                        "role": "user",
                        "content": f"以下是从附件 PDF 文档中提取的内容，请参考：\n\n{text[:5000]}",
                    })
                    logger.info(f"PDF 附件已解析并入上下文: {url[:50]}...")

        # 添加历史消息
        messages.extend(context_messages)

        return messages