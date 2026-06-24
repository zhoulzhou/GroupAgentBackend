"""联网搜索工具 - 支持 SerpAPI / Bing 搜索，带 Redis 缓存"""
import hashlib
import json

import httpx
from loguru import logger

from app.config import settings
from app.utils.redis_client import redis_get, redis_set

SEARCH_CACHE_TTL = 3600  # 缓存 1 小时


class WebSearchTool:
    """联网搜索工具"""

    def __init__(self):
        self.serpapi_key = settings.SERPAPI_KEY
        self.bing_key = settings.BING_API_KEY

    async def search(self, query: str, num_results: int = 5) -> str:
        """
        执行联网搜索

        Args:
            query: 搜索关键词
            num_results: 返回结果数量

        Returns:
            格式化后的搜索结果文本
        """
        # 确定搜索源
        if self.serpapi_key:
            source = "serpapi"
        elif self.bing_key:
            source = "bing"
        else:
            logger.warning("未配置搜索 API Key，跳过搜索")
            return ""

        # 检查缓存（缓存 key 加入搜索源标识）
        cache_key = f"search_cache:{source}:{hashlib.md5(query.encode()).hexdigest()}"
        cached = await redis_get(cache_key)
        if cached:
            logger.info(f"搜索缓存命中: {query}")
            return cached

        try:
            if source == "serpapi":
                results = await self._search_serpapi(query, num_results)
            else:
                results = await self._search_bing(query, num_results)

            # 格式化结果
            formatted = self._format_results(query, results)

            # 缓存结果
            await redis_set(cache_key, formatted, expire=SEARCH_CACHE_TTL)

            return formatted

        except Exception as e:
            logger.error(f"搜索失败: {e}")
            return ""

    async def _search_serpapi(self, query: str, num: int) -> list[dict]:
        """SerpAPI 搜索"""
        url = "https://serpapi.com/search"
        params = {
            "q": query,
            "api_key": self.serpapi_key,
            "num": num,
            "engine": "google",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        results = []
        for item in data.get("organic_results", [])[:num]:
            results.append({
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "snippet": item.get("snippet", ""),
            })

        return results

    async def _search_bing(self, query: str, num: int) -> list[dict]:
        """Bing 搜索"""
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {"Ocp-Apim-Subscription-Key": self.bing_key}
        params = {"q": query, "count": num}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

        results = []
        for item in data.get("webPages", {}).get("value", [])[:num]:
            results.append({
                "title": item.get("name", ""),
                "link": item.get("url", ""),
                "snippet": item.get("snippet", ""),
            })

        return results

    def _format_results(self, query: str, results: list[dict]) -> str:
        """格式化搜索结果为文本"""
        if not results:
            return f"搜索「{query}」没有找到相关结果。"

        lines = [f"搜索「{query}」的结果："]
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r.get('title', '')}")
            lines.append(f"   {r.get('snippet', '')}")
            lines.append(f"   链接: {r.get('link', '')}")
            lines.append("")

        return "\n".join(lines)