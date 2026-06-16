"""MinIO 对象存储客户端封装"""
import uuid
from io import BytesIO

from minio import Minio
from loguru import logger

from app.config import settings

_minio_client: Minio | None = None


def get_minio_client() -> Minio:
    """获取 MinIO 客户端单例"""
    global _minio_client
    if _minio_client is None:
        _minio_client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        _ensure_bucket(_minio_client)
    return _minio_client


def _ensure_bucket(client: Minio) -> None:
    """确保目标 bucket 存在，不存在则创建"""
    try:
        found = client.bucket_exists(settings.MINIO_BUCKET)
        if not found:
            client.make_bucket(settings.MINIO_BUCKET)
            logger.info(f"MinIO Bucket [{settings.MINIO_BUCKET}] 已创建")
    except Exception as e:
        logger.error(f"MinIO Bucket 初始化失败: {e}")
        raise


async def upload_file(file_bytes: bytes, filename: str, content_type: str) -> str:
    """上传文件到 MinIO，返回访问 URL"""
    client = get_minio_client()

    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    object_name = f"{uuid.uuid4()}.{ext}" if ext else str(uuid.uuid4())

    try:
        client.put_object(
            bucket_name=settings.MINIO_BUCKET,
            object_name=object_name,
            data=BytesIO(file_bytes),
            length=len(file_bytes),
            content_type=content_type,
        )

        url = f"{'https' if settings.MINIO_SECURE else 'http'}://{settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET}/{object_name}"
        logger.info(f"文件上传成功: {url}")
        return url

    except Exception as e:
        logger.error(f"MinIO 文件上传失败: {e}")
        from app.core.exceptions import UploadError
        raise UploadError(f"文件上传失败: {str(e)}")