"""Account operations — CRUD with username uniqueness and password hashing."""

from core.auth.security import hash_password, verify_password
from core.http.exceptions import ConflictException, NotFoundException, UnauthorizedException
from src.account.models.account import Account
from src.account.repositories.account import AccountRepository
from src.enums import Role


class AccountOperations:
    def __init__(self, account_repo: AccountRepository) -> None:
        self.repo = account_repo

    async def get_all(self, role: Role | None = None) -> list[Account]:
        return await self.repo.get_all(role=role)

    async def create(self, username: str, password: str, name: str, role: str) -> Account:
        await self._assert_username_free(username)
        return await self.repo.create(Account(
            username=username,
            password=hash_password(password),
            name=name,
            role=Role(role),
            active=True,
        ))

    async def update(self, uid: str, name: str | None, username: str | None, password: str | None) -> Account:
        account = await self.get_or_404(uid)
        data = {}
        if name is not None:
            data["name"] = name
        if username and username != account.username:
            await self._assert_username_free(username)
            data["username"] = username
        if password:
            data["password"] = hash_password(password)
        if data:
            await self.repo.update(account.id, data)
        return await self.repo.get_by_uid(uid)

    async def delete(self, uid: str) -> Account:
        account = await self.get_or_404(uid)
        await self.repo.soft_delete(account.id)
        return account

    async def get_or_404(self, uid: str) -> Account:
        account = await self.repo.get_by_uid(uid)
        if not account:
            raise NotFoundException(f"Account '{uid}' not found")
        return account

    async def authenticate(self, username: str, password: str) -> "Account":
        account = await self.repo.get_by_username(username)
        if not account or not account.active or not verify_password(password, account.password):
            raise UnauthorizedException("Invalid credentials")
        return account

    async def _assert_username_free(self, username: str) -> None:
        if await self.repo.get_by_username(username):
            raise ConflictException(f"Username '{username}' is already taken")
