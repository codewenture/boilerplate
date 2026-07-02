"""Abstract base models — inherited by all domain models.

BaseModel        → full entities (id, uid, status, is_deleted, created_at, updated_at)
BaseDetailModel  → child/detail rows (id, created_at, updated_at)

Timestamps strategy (driver-aware)
-----------------------------------
  mysql / postgres  → DB triggers manage created_at / updated_at (see db/helpers.py).
                      Python defaults below are a safety net only.
  sqlite            → No triggers; Python defaults are the sole source.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, SmallInteger, String
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """DATETIME column that always returns timezone-aware UTC datetimes.

    MySQL / SQLite have no native timezone — this decorator attaches UTC on read
    so datetimes are always tz-aware regardless of the driver.
    Serialized as ISO 8601 with Z suffix by CamelJSONResponse.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class BaseModel(Base):
    """Full entity base — use for main domain tables."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    uid: Mapped[str] = mapped_column(
        String(36), unique=True, index=True, nullable=False, default=lambda: str(uuid.uuid4())
    )
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # MySQL/PostgreSQL: DB triggers set these. SQLite: Python defaults are used.
    created_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True, default=_utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True, default=_utcnow, onupdate=_utcnow
    )


class BaseDetailModel(Base):
    """Lightweight detail/child row base — use for child tables."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    created_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True, default=_utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True, default=_utcnow, onupdate=_utcnow
    )
