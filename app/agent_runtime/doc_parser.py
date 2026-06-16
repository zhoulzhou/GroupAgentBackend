"""PDF 文档解析工具"""
from io import BytesIO

import httpx
import pdfplumber
from loguru import logger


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
                return self._extract_text(response.content)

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