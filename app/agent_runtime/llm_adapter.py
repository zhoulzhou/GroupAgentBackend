"""LLM 统一适配器 - 封装 DeepSeek/Claude/通义千问/GLM/豆包 等厂商 API"""
import httpx
from typing import Any
from loguru import logger

from app.config import settings


# 各厂商 API 端点映射
PROVIDER_BASE_URLS: dict[str, str] = {
    "deepseek": settings.LLM_DEEPSEEK_BASE_URL,
    "claude": settings.LLM_CLAUDE_BASE_URL,
    "qwen": settings.LLM_QWEN_BASE_URL,
    "glm": settings.LLM_GLM_BASE_URL,
    "doubao": settings.LLM_DOUBAO_BASE_URL,
}


class LLMAdapter:
    """统一 LLM 调用适配器"""

    def __init__(self, model_provider: str, model_name: str, api_key: str):
        self.provider = model_provider.lower()
        self.model = model_name
        self.api_key = api_key

        if self.provider not in PROVIDER_BASE_URLS:
            raise ValueError(f"不支持的 LLM 厂商: {self.provider}，支持: {list(PROVIDER_BASE_URLS.keys())}")

        self.base_url = PROVIDER_BASE_URLS[self.provider]

    async def chat(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """
        调用 LLM 生成回复

        Args:
            system_prompt: 系统人设 Prompt
            messages: 历史对话消息列表 [{"role": "user/assistant", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大输出 token 数

        Returns:
            {"content": "生成的文本", "usage": {"prompt_tokens": N, "completion_tokens": N, "total_tokens": N}}
        """
        try:
            if self.provider == "claude":
                return await self._chat_claude(system_prompt, messages, temperature, max_tokens)
            else:
                # deepseek/qwen/glm/doubao 均兼容 OpenAI 格式
                return await self._chat_openai_format(system_prompt, messages, temperature, max_tokens)
        except httpx.TimeoutException:
            logger.error(f"[{self.provider}] LLM 调用超时")
            raise
        except Exception as e:
            logger.error(f"[{self.provider}] LLM 调用异常: {e}")
            raise

    async def _chat_openai_format(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """OpenAI 兼容格式调用 (DeepSeek/Qwen/GLM/豆包)"""
        # 构建消息列表
        chat_messages = [{"role": "system", "content": system_prompt}]
        chat_messages.extend(messages)

        # 根据厂商调整端点
        if self.provider == "deepseek":
            url = f"{self.base_url}/chat/completions"
        elif self.provider == "qwen":
            url = f"{self.base_url}/chat/completions"
        elif self.provider == "glm":
            url = f"{self.base_url}/chat/completions"
        elif self.provider == "doubao":
            url = f"{self.base_url}/chat/completions"
        else:
            url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})

        return {
            "content": choice["message"]["content"],
            "usage": {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
        }

    async def _chat_claude(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """Claude API 格式调用"""
        url = f"{self.base_url}/messages"

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        # 将 OpenAI 格式消息转为 Claude 格式
        claude_messages = []
        for msg in messages:
            claude_messages.append({
                "role": msg["role"],
                "content": msg["content"],
            })

        payload = {
            "model": self.model,
            "system": system_prompt,
            "messages": claude_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        content_blocks = data.get("content", [])
        text_content = ""
        for block in content_blocks:
            if block.get("type") == "text":
                text_content += block.get("text", "")

        usage = data.get("usage", {})

        return {
            "content": text_content,
            "usage": {
                "prompt_tokens": usage.get("input_tokens", 0),
                "completion_tokens": usage.get("output_tokens", 0),
                "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            },
        }