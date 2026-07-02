"""Generic async SQL repository — base class for all entity repositories."""

from typing import Generic, Type, TypeVar

from sqlalchemy import func, select, update as sa_update
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseSQLRepository(Generic[ModelT]):
    """Async CRUD base. Subclasses declare `model: Type[ModelT]` as a class attribute."""

    model: Type[ModelT]

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, record_id: int) -> ModelT | None:
        result = await self.db.execute(
            select(self.model).where(
                self.model.id == record_id,
                self.model.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_uid(self, uid: str) -> ModelT | None:
        result = await self.db.execute(
            select(self.model).where(
                self.model.uid == uid,
                self.model.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_all(self) -> list[ModelT]:
        result = await self.db.execute(
            select(self.model).where(self.model.is_deleted.is_(False))
        )
        return list(result.scalars().all())

    async def get_where(self, *conditions: ColumnElement[bool], order_by=None) -> list[ModelT]:
        q = select(self.model).where(self.model.is_deleted.is_(False), *conditions)
        if order_by is not None:
            q = q.order_by(order_by)
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def get_one_where(self, *conditions: ColumnElement[bool]) -> ModelT | None:
        result = await self.db.execute(
            select(self.model).where(self.model.is_deleted.is_(False), *conditions)
        )
        return result.scalar_one_or_none()

    async def create(self, instance: ModelT) -> ModelT:
        self.db.add(instance)
        await self.db.flush()
        await self.db.refresh(instance)
        return instance

    async def update(self, record_id: int, values: dict) -> None:
        await self.db.execute(
            sa_update(self.model)
            .where(self.model.id == record_id)
            .values(**values)
        )

    async def soft_delete(self, record_id: int) -> None:
        await self.db.execute(
            sa_update(self.model)
            .where(self.model.id == record_id)
            .values(is_deleted=True)
        )

    async def paginate(
        self,
        offset: int = 0,
        limit: int = 20,
        conditions: list[ColumnElement[bool]] | None = None,
        order_by=None,
    ) -> dict:
        where = [self.model.is_deleted.is_(False), *(conditions or [])]
        total = (
            await self.db.execute(
                select(func.count()).select_from(self.model).where(*where)
            )
        ).scalar_one()
        q = select(self.model).where(*where).offset(offset).limit(limit)
        if order_by is not None:
            q = q.order_by(order_by)
        records = list((await self.db.execute(q)).scalars().all())
        return {"total": total, "offset": offset, "limit": limit, "records": records}
