"""Account response schemas."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AccountOut(BaseModel):
    """Public account representation — never includes password."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    username: str
    role: str
    active: bool
    created_at: datetime | None = None

    @classmethod
    def from_model(cls, account) -> "AccountOut":
        return cls(
            id=account.uid,
            name=account.name,
            username=account.username,
            role=account.role.value,
            active=account.active,
            created_at=account.created_at,
        )


class AdminAccountOut(AccountOut):
    """Extended account view for admin endpoints."""

    updated_at: datetime | None = None

    @classmethod
    def from_model(cls, account) -> "AdminAccountOut":
        return cls(
            id=account.uid,
            name=account.name,
            username=account.username,
            role=account.role.value,
            active=account.active,
            created_at=account.created_at,
            updated_at=account.updated_at,
        )
