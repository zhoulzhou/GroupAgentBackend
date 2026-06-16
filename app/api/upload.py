"""文件上传模块路由"""
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.schemas.common import ApiResp
from app.utils.minio_client import upload_file
from app.core.exceptions import UploadError

upload_router = APIRouter(prefix="/upload", tags=["文件上传"])


@upload_router.post("/file", response_model=ApiResp[list[str]])
async def upload_files(
    files: list[UploadFile] = File(..., description="上传文件列表"),
    db: AsyncSession = Depends(get_db),
):
    """上传文件到 MinIO"""
    if not files:
        raise UploadError("请选择要上传的文件")

    urls = []
    for file in files:
        content = await file.read()
        url = await upload_file(
            file_bytes=content,
            filename=file.filename or "unknown",
            content_type=file.content_type or "application/octet-stream",
        )
        urls.append(url)

    return ApiResp(code=0, msg="success", data=urls)