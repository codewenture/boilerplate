"""Auth controller — login and current-user endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth.dependencies import get_current_user
from core.auth.security import create_access_token
from core.http.response import ApiResponse
from db.deps import get_db
from src.account.repositories.account import AccountRepository
from src.account.schemas.request import LoginRequest
from src.account.services.service import AccountService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_service(db: AsyncSession = Depends(get_db)) -> AccountService:
    return AccountService(account_repo=AccountRepository(db))


@router.post("/login")
async def login(
    body: LoginRequest,
    service: AccountService = Depends(get_service),
):
    account = await service.authenticate_account(body.username, body.password)
    token = create_access_token({
        "sub": account.uid,
        "role": account.role.value,
        "name": account.name,
    })
    return ApiResponse.success({
        "token": token,
        "user": {
            "id": account.uid,
            "name": account.name,
            "username": account.username,
            "role": account.role.value,
        },
    })


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return ApiResponse.success(user)
