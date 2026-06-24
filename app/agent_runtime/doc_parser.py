"""PDF 文档解析工具"""
import asyncio
from io import BytesIO

import httpx
import pdfplumber
from loguru import logger


# 文件大小限制：50MB
MAX_PDF_SIZE: int = 50 * 1024 * 1024


class DocParser:
    """文档解析工具"""

    async def parse_pdf_from_url(self, url: str) -> str:
        """
        从 URL 下载并解析 PDF 文档

        Args:
            url: PDF 文件 URL

        Returns:
            提取的文本内容
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.get(url)
                response.raise_for_status()

                # 文件大小限制检查
                content_length = int(response.headers.get("Content-Length", 0))
                if content_length > MAX_PDF_SIZE:
                    logger.error(f"PDF 文件过大（{content_length} 字节），超过 50MB 限制: url={url}")
                    return ""

                # 通过 asyncio.to_thread 包装同步解析逻辑，避免阻塞事件循环
                return await asyncio.to_thread(self._extract_text, response.content)

        except Exception as e:
            logger.error(f"PDF 解析失败: url={url}, error={e}")
            return ""

    def parse_pdf_from_bytes(self, content: bytes) -> str:
        """
        从字节流解析 PDF 文档

        Args:
            content: PDF 文件字节内容

        Returns:
            提取的文本内容
        """
        return self._extract_text(content)

    def _extract_text(self, content: bytes) -> str:
        """从 PDF 字节内容提取文本"""
        text_parts = []
        try:
            with pdfplumber.open(BytesIO(content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as e:
            logger.error(f"PDF 文本提取失败: {e}")
            return ""

        return "\n\n".join(text_parts)