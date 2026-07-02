"""Account admin controller — CRUD operations (admin/super_admin only)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth.dependencies import require_role
from core.http.response import ApiResponse
from db.deps import get_db
from src.account.repositories.account import AccountRepository
from src.account.schemas.request import CreateAccountRequest, UpdateAccountRequest
from src.account.services.service import AccountService
from src.account.transformers import account_transformer

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


def get_service(db: AsyncSession = Depends(get_db)) -> AccountService:
    return AccountService(account_repo=AccountRepository(db))


@router.get("")
async def get_accounts(
    _: dict = Depends(require_role("admin", "super_admin")),
    service: AccountService = Depends(get_service),
):
    accounts = await service.get_accounts()
    return ApiResponse.success([await account_transformer.item(a) for a in accounts])


@router.post("")
async def create_account(
    body: CreateAccountRequest,
    _: dict = Depends(require_role("admin", "super_admin")),
    service: AccountService = Depends(get_service),
):
    account = await service.create_account(body)
    return ApiResponse.success(await account_transformer.item(account))


@router.patch("/{uid}")
async def update_account(
    uid: str,
    body: UpdateAccountRequest,
    _: dict = Depends(require_role("admin", "super_admin")),
    service: AccountService = Depends(get_service),
):
    account = await service.update_account(uid, body)
    return ApiResponse.success(await account_transformer.item(account))


@router.delete("/{uid}")
async def delete_account(
    uid: str,
    _: dict = Depends(require_role("admin", "super_admin")),
    service: AccountService = Depends(get_service),
):
    await service.delete_account(uid)
    return ApiResponse.success({"deleted": True})
