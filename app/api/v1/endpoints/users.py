from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_current_admin

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserLogin, TokenResponse
from app.services.user import UserService


def get_user_service(session: AsyncSession = Depends(get_db)):
    return UserService(session)


router = APIRouter()


@router.get("/me")
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/admin-check")
async def admin_check(current_admin: User = Depends(get_current_admin)):
    return {
        "message": "Welcome, Admin!",
        "username": current_admin.username,
    }


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register_user(
    user_data: UserCreate, service: UserService = Depends(get_user_service)
):

    try:
        return await service.register_user(user_data)

    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login_user(
    login_data: UserLogin, service: UserService = Depends(get_user_service)
):
    try:
        return await service.login_user(login_data)

    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error))
