"""MinIO 对象存储客户端封装"""
import asyncio
import os
import threading
import uuid
from datetime import timedelta
from io import BytesIO

from minio import Minio
from loguru import logger

from app.config import settings

_minio_client: Minio | None = None
_minio_lock = threading.Lock()

# 文件类型白名单（扩展名小写）
ALLOWED_EXTENSIONS: set[str] = {
    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
    "txt", "md", "csv", "json", "xml",
    "png", "jpg", "jpeg", "gif", "bmp", "webp", "svg",
    "zip", "tar", "gz", "rar", "7z",
    "mp3", "mp4", "wav", "mov",
}

# 文件大小限制：10MB
MAX_FILE_SIZE: int = 10 * 1024 * 1024

# 预签名 URL 过期时间，7 天
PRESIGNED_URL_EXPIRY: timedelta = timedelta(days=7)


async def get_minio_client() -> Minio:
    """获取 MinIO 客户端单例（线程安全）"""
    global _minio_client
    if _minio_client is None:
        with _minio_lock:
            # 双重检查，避免在等待锁期间已被其他协程初始化
            if _minio_client is None:
                client = Minio(
                    endpoint=settings.MINIO_ENDPOINT,
                    access_key=settings.MINIO_ACCESS_KEY,
                    secret_key=settings.MINIO_SECRET_KEY,
                    secure=settings.MINIO_SECURE,
                )
                await asyncio.to_thread(_ensure_bucket, client)
                _minio_client = client
    return _minio_client


def _ensure_bucket(client: Minio) -> None:
    """确保目标 bucket 存在，不存在则创建"""
    try:
        found = client.bucket_exists(settings.MINIO_BUCKET)
        if not found:
            client.make_bucket(settings.MINIO_BUCKET)
            logger.info("MinIO Bucket 已创建")
    except Exception as e:
        logger.error(f"MinIO Bucket 初始化失败: {e}")
        raise


def _extract_extension(filename: str) -> str:
    """从文件名提取扩展名（小写），处理边界情况（如 filename="."）"""
    # os.path.splitext 对 "." 返回 (".", "")，避免 rsplit 的边界问题
    _, ext = os.path.splitext(filename)
    return ext.lstrip(".").lower() if ext else ""


async def upload_file(file_bytes: bytes, filename: str, content_type: str) -> str:
    """
    上传文件到 MinIO，返回预签名访问 URL

    Args:
        file_bytes: 文件字节内容
        filename: 原始文件名
        content_type: MIME 类型

    Returns:
        带过期时间的预签名访问 URL
    """
    from app.core.exceptions import UploadError

    # 文件大小校验
    if len(file_bytes) > MAX_FILE_SIZE:
        raise UploadError(f"文件大小超过限制（最大 {MAX_FILE_SIZE // 1024 // 1024}MB）")

    # 文件类型白名单校验
    ext = _extract_extension(filename)
    if not ext or ext not in ALLOWED_EXTENSIONS:
        raise UploadError("不支持的文件类型")

    object_name = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())

    try:
        client = await get_minio_client()
        # 通过 asyncio.to_thread 包装阻塞调用，避免阻塞事件循环
        await asyncio.to_thread(
            client.put_object,
            bucket_name=settings.MINIO_BUCKET,
            object_name=object_name,
            data=BytesIO(file_bytes),
            length=len(file_bytes),
            content_type=content_type,
        )

        # 生成带过期时间的预签名 URL（替代直链）
        url = await asyncio.to_thread(
            client.presigned_get_object,
            settings.MINIO_BUCKET,
            object_name,
            PRESIGNED_URL_EXPIRY,
        )
        logger.info(f"文件上传成功: {object_name}")
        return url

    except UploadError:
        raise
    except Exception as e:
        # 不暴露 endpoint/bucket 等底层细节
        logger.error(f"MinIO 文件上传失败: {e}")
        raise UploadError("文件上传失败，请稍后重试")
