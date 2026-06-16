﻿"""GroupAgent IM 网关服务 - FastAPI 主入口"""
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.core.exceptions import register_exception_handlers

# 配置 loguru
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG" if settings.DEBUG else "INFO",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("GroupAgent IM 网关服务启动中...")
    # 初始化 Redis 连接池（延迟导入避免循环引用）
    from app.utils.redis_client import init_redis
    await init_redis()
    logger.info("GroupAgent IM 网关服务已就绪")
    yield
    # 关闭资源
    from app.utils.redis_client import close_redis
    await close_redis()
    logger.info("GroupAgent IM 网关服务已关闭")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_TITLE,
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 限流中间件
    app.state.limiter = None  # limiter will be set via SlowAPIMiddleware
    app.add_middleware(SlowAPIMiddleware)

    # 注册异常处理器
    register_exception_handlers(app)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # 注册路由（延迟导入）
    from app.api.router import api_router
    app.include_router(api_router)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main_gateway:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )