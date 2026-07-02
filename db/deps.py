"""FastAPI dependency for database session injection.

Usage
-----
    from db.deps import get_db
    from sqlalchemy.ext.asyncio import AsyncSession

    @router.post("/example")
    async def create_example(
        data: ExampleSchema,
        db: AsyncSession = Depends(get_db),
    ):
        ...

The session is:
- Opened at the start of each request
- Committed on success
- Rolled back on any exception
- Always closed after the response is sent

When DB_ENABLED=false, get_db() raises RuntimeError immediately — do not
inject it into routes for DB-less projects.
"""

import logging
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from db.database import AsyncSessionLocal

logger = logging.getLogger(__name__)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    if AsyncSessionLocal is None:
        raise RuntimeError(
            "Database is disabled (DB_ENABLED=false). "
            "Remove the get_db dependency from any routes that don't need it."
        )
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
