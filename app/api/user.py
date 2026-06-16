"""用户模块路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.schemas.common import ApiResp
from app.schemas.user import LoginRequest, LoginResponse, UserOut
from app.services import user_service
from app.core.security import create_access_token
from app.models.user import User

user_router = APIRouter(prefix="/user", tags=["用户模块"])


@user_router.post("/login", response_model=ApiResp[LoginResponse])
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    user = await user_service.authenticate(db, req.username, req.password)

    token = create_access_token({
        "uid": user.uid,
        "username": user.username,
        "is_admin": user.is_admin,
    })

    return ApiResp(
        code=0,
        msg="success",
        data=LoginResponse(
            token=token,
            user=UserOut.model_validate(user),
        )
    )


@user_router.get("/info", response_model=ApiResp[UserOut])
async def get_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return ApiResp(
        code=0,
        msg="success",
        data=UserOut.model_validate(current_user),
    )