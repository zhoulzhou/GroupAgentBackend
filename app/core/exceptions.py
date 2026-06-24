"""全局自定义异常定义"""
from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger


class AppException(Exception):
    """应用统一异常"""
    def __init__(self, code: int, msg: str, status_code: int = 400):
        self.code = code
        self.msg = msg
        self.status_code = status_code
        super().__init__(msg)


# 具体异常子类
class TokenInvalidError(AppException):
    def __init__(self, msg: str = "Token 无效或已过期，请重新登录"):
        super().__init__(code=401, msg=msg, status_code=401)


class ForbiddenError(AppException):
    def __init__(self, msg: str = "无权限执行此操作"):
        super().__init__(code=403, msg=msg, status_code=403)


class NotFoundError(AppException):
    def __init__(self, msg: str = "请求的资源不存在"):
        super().__init__(code=404, msg=msg, status_code=404)


class RateLimitError(AppException):
    def __init__(self, msg: str = "请求过于频繁，请稍后重试"):
        super().__init__(code=429, msg=msg, status_code=429)


class ParamValidationError(AppException):
    def __init__(self, msg: str = "参数校验错误"):
        super().__init__(code=10001, msg=msg, status_code=400)


class DBError(AppException):
    def __init__(self, msg: str = "数据库操作失败"):
        super().__init__(code=10002, msg=msg, status_code=500)


class LLMError(AppException):
    def __init__(self, msg: str = "LLM 调用接口异常"):
        super().__init__(code=10003, msg=msg, status_code=500)


class SearchError(AppException):
    def __init__(self, msg: str = "搜索工具调用失败"):
        super().__init__(code=10004, msg=msg, status_code=500)


class UploadError(AppException):
    def __init__(self, msg: str = "文件上传/解析失败"):
        super().__init__(code=10005, msg=msg, status_code=500)


class DiscussError(AppException):
    def __init__(self, msg: str = "研讨任务执行异常"):
        super().__init__(code=20001, msg=msg, status_code=500)


# 全局异常处理器
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    logger.warning(f"[{exc.code}] {exc.msg} | {request.method} {request.url.path}")
    from app.core.response import ApiResp
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResp.error(code=exc.code, msg=exc.msg).model_dump(),
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(f"未捕获异常 | {request.method} {request.url.path}: {exc}", exc_info=True)
    from app.core.response import ApiResp
    return JSONResponse(
        status_code=500,
        content=ApiResp.error(code=500, msg="服务器内部错误").model_dump(),
    )


def register_exception_handlers(app):
    """注册全局异常处理器到 FastAPI app"""
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)