﻿"""总路由注册"""
from fastapi import APIRouter

from app.api.upload import upload_router
from app.api.user import user_router
from app.api.group import group_router
from app.api.agent import agent_router
from app.api.message import message_router
from app.api.discuss import discuss_router

api_router = APIRouter(prefix="/api")

# 注册各模块路由
api_router.include_router(upload_router)
api_router.include_router(user_router)
api_router.include_router(group_router)
api_router.include_router(agent_router)
api_router.include_router(message_router)
api_router.include_router(discuss_router)