"""AccountService — orchestrator for account operations."""

from src.account.models.account import Account
from src.account.repositories.account import AccountRepository
from src.account.schemas.request import CreateAccountRequest, UpdateAccountRequest
from src.account.services.account import AccountOperations



class AccountService:
    def __init__(self, account_repo: AccountRepository) -> None:
        self.accounts = AccountOperations(account_repo)

    async def get_accounts(self) -> list[Account]:
        return await self.accounts.get_all()

    async def create_account(self, body: CreateAccountRequest) -> Account:
        return await self.accounts.create(body.username, body.password, body.name, body.role)

    async def update_account(self, uid: str, body: UpdateAccountRequest) -> Account:
        return await self.accounts.update(uid, body.name, body.username, body.password)

    async def delete_account(self, uid: str) -> None:
        await self.accounts.delete(uid)

    async def authenticate_account(self, username: str, password: str) -> Account:
        return await self.accounts.authenticate(username, password)
