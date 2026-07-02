"""Account SQLAlchemy model — login credential entity."""

from sqlalchemy import Boolean, Enum as SAEnum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from db.base_model import BaseModel
from src.enums import Role


class Account(BaseModel):
    __tablename__ = "accounts"

    username: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[Role] = mapped_column(
        SAEnum(Role, name="account_role_enum", values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
    )
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        Index("ix_accounts_role", "role"),
        Index("ix_accounts_active", "active"),
        Index("ix_accounts_is_deleted", "is_deleted"),
    )
