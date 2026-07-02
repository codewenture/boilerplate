"""SQLAlchemy async engine, session factory, and declarative base.

Usage
-----
- Models:     from db.database import Base
- Migrations: alembic/env.py uses Base.metadata and db_settings.sync_url
- Routes:     use get_db() from db.deps (not this module directly)

When DB_ENABLED=false, engine and AsyncSessionLocal are None.
Any route that injects get_db() will raise a RuntimeError at request time.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config.db import get_db_settings

logger = logging.getLogger(__name__)

_db = get_db_settings()


class Base(DeclarativeBase):
    pass


if _db.DB_ENABLED:
    _kwargs = dict(
        echo=_db.DB_ECHO,
        pool_pre_ping=True,
    )
    # SQLite uses a different pool (StaticPool) and doesn't support pool settings
    if _db.DB_DRIVER != "sqlite":
        _kwargs.update(
            pool_size=_db.DB_POOL_SIZE,
            max_overflow=_db.DB_MAX_OVERFLOW,
            pool_timeout=_db.DB_POOL_TIMEOUT,
            pool_recycle=_db.DB_POOL_RECYCLE,
        )
    else:
        from sqlalchemy.pool import StaticPool
        _kwargs["poolclass"] = StaticPool
        _kwargs["connect_args"] = {"check_same_thread": False}

    engine = create_async_engine(_db.async_url, **_kwargs)
    AsyncSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,         # keep objects usable after commit
    )
else:
    engine = None
    AsyncSessionLocal = None
