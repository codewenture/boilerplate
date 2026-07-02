"""Account SQL repository."""

from sqlalchemy import select

from db.repository import BaseSQLRepository
from src.account.models.account import Account
from src.enums import Role


class AccountRepository(BaseSQLRepository[Account]):
    model = Account

    async def get_by_username(self, username: str) -> Account | None:
        result = await self.db.execute(
            select(Account).where(Account.username == username, Account.is_deleted == 0)
        )
        return result.scalar_one_or_none()

    async def get_all(self, role: Role | None = None) -> list[Account]:
        query = select(Account).where(Account.is_deleted == 0)
        if role is not None:
            query = query.where(Account.role == role)
        result = await self.db.execute(query)
        return list(result.scalars().all())
