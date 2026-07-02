# /new-module

Scaffold a complete new module following the project's standard structure.

## Usage

```
/new-module <module_name>
```

Example: `/new-module product`

---

## What this command does

Creates `src/<module_name>/` with all layers wired together, following the exact same patterns as `src/account/`. The developer only needs to fill in the fields, route logic, and business rules.

---

## Before starting

Read these files before writing anything — they are the source of truth for patterns and base columns:

- `db/base_model.py` — base column definitions for migrations
- `src/account/` — reference module to follow

If either file is missing or unreadable, stop and ask the developer to provide the relevant context before continuing.

---

## Step-by-step instructions

Use `$ARGUMENTS` as the module name (e.g. `product`). Convert to snake_case for file names, PascalCase for class names.

### 1. Plan first

State the list of files you will create and confirm with the developer before writing anything.

### 2. Create directory structure

```
src/<module>/
├── __init__.py
├── models/
│   ├── __init__.py
│   └── <module>.py
├── repositories/
│   ├── __init__.py
│   └── <module>.py
├── services/
│   ├── __init__.py
│   └── <module>.py
├── schemas/
│   ├── __init__.py
│   ├── request.py
│   └── response.py
├── controllers/
│   ├── __init__.py
│   └── <module>.py
└── transformers.py
```

### 3. Model — `src/<module>/models/<module>.py`

```python
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from db.base_model import BaseModel


class <Module>(BaseModel):
    __tablename__ = "<module>s"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    # TODO: add fields
```

Rules:

- Always inherit from `BaseModel` (or `BaseDetailModel` for child tables).
- Table name is plural snake_case.
- Do not set `created_at` / `updated_at` — triggers handle them.
- Add indexes for any column that will be filtered or sorted.

### 4. Repository — `src/<module>/repositories/<module>.py`

```python
from db.repository import BaseSQLRepository
from src.<module>.models.<module> import <Module>


class <Module>Repository(BaseSQLRepository[<Module>]):
    model = <Module>

    # Add custom query methods here.
    # BaseSQLRepository provides: get_by_id, get_by_uid, get_all,
    # get_where, get_one_where, create, update, soft_delete, paginate.
```

Rules:

- Repositories only raise DB-level errors — never `AppException`.
- All queries automatically filter `is_deleted=False` via `BaseSQLRepository`.

### 5. Service — `src/<module>/services/<module>.py`

```python
from core.http.exceptions import ConflictException, NotFoundException
from src.<module>.models.<module> import <Module>
from src.<module>.repositories.<module> import <Module>Repository


class <Module>Operations:
    def __init__(self, repo: <Module>Repository) -> None:
        self.repo = repo

    async def get_all(self) -> list[<Module>]:
        return await self.repo.get_all()

    async def get_or_404(self, uid: str) -> <Module>:
        obj = await self.repo.get_by_uid(uid)
        if not obj:
            raise NotFoundException(f"<Module> not found")
        return obj

    async def create(self, name: str) -> <Module>:
        # TODO: add uniqueness check if needed (raise ConflictException)
        return await self.repo.create(<Module>(name=name))

    async def update(self, uid: str, name: str | None) -> <Module>:
        obj = await self.get_or_404(uid)
        if name is not None:
            await self.repo.update(obj.id, {"name": name})
        return await self.repo.get_by_uid(uid)

    async def delete(self, uid: str) -> None:
        obj = await self.get_or_404(uid)
        await self.repo.soft_delete(obj.id)
```

### 6. Schemas — `src/<module>/schemas/request.py`

```python
from typing import Optional
from pydantic import Field
from core.http.schemas import BaseSchema
from src.constants import LIMIT_NAME


class Create<Module>Request(BaseSchema):
    name: str = Field(..., max_length=LIMIT_NAME)
    # TODO: add fields


class Update<Module>Request(BaseSchema):
    name: Optional[str] = Field(default=None, max_length=LIMIT_NAME)
    # TODO: add optional fields
```

### 7. Transformer — `src/<module>/transformers.py`

```python
from core.utils.transformer import Transformer


class <Module>Transformer(Transformer):
    async def transform(self, obj) -> dict:
        return {
            "id": obj.uid,
            "name": obj.name,
            "createdAt": obj.created_at,
            "updatedAt": obj.updated_at,
            # TODO: add fields
        }


<module>_transformer = <Module>Transformer()
```

### 8. Controller — `src/<module>/controllers/<module>.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth.dependencies import require_role
from core.http.response import ApiResponse
from db.deps import get_db
from src.<module>.repositories.<module> import <Module>Repository
from src.<module>.schemas.request import Create<Module>Request, Update<Module>Request
from src.<module>.services.<module> import <Module>Operations
from src.<module>.transformers import <module>_transformer

router = APIRouter(prefix="/api/<module>s", tags=["<module>s"])


def _ops(db: AsyncSession = Depends(get_db)) -> <Module>Operations:
    return <Module>Operations(<Module>Repository(db))


@router.get("")
async def list_<module>s(
    _: dict = Depends(require_role("admin", "super_admin")),
    ops: <Module>Operations = Depends(_ops),
):
    items = await ops.get_all()
    return ApiResponse.success([await <module>_transformer.item(i) for i in items])


@router.post("")
async def create_<module>(
    body: Create<Module>Request,
    _: dict = Depends(require_role("admin", "super_admin")),
    ops: <Module>Operations = Depends(_ops),
):
    item = await ops.create(body.name)
    return ApiResponse.success(await <module>_transformer.item(item))


@router.patch("/{uid}")
async def update_<module>(
    uid: str,
    body: Update<Module>Request,
    _: dict = Depends(require_role("admin", "super_admin")),
    ops: <Module>Operations = Depends(_ops),
):
    item = await ops.update(uid, body.name)
    return ApiResponse.success(await <module>_transformer.item(item))


@router.delete("/{uid}")
async def delete_<module>(
    uid: str,
    _: dict = Depends(require_role("admin", "super_admin")),
    ops: <Module>Operations = Depends(_ops),
):
    await ops.delete(uid)
    return ApiResponse.success({"deleted": True})
```

### 9. Register router in `main.py`

Read `main.py`, then make two edits:

1. Add the import after the last existing router import line:

```python
from src.<module>.controllers.<module> import router as <module>_router
```

2. Add inside `create_app()` after the last existing `app.include_router(...)` call:

```python
app.include_router(<module>_router)
```

### 10. Import model in `alembic/env.py`

Read `alembic/env.py`, then add after the last existing model import line:

```python
import src.<module>.models.<module>  # noqa: F401, E402
```

### 11. Generate the migration

First, read `db/base_model.py` to get the current base columns. Use those column definitions as the source of truth — do not hardcode them.

Run:

```bash
make migration msg="create <module>s table"
```

Read the generated file in `alembic/versions/` and fill in the base columns from `BaseModel` (exactly as defined in `db/base_model.py`), then leave a clear placeholder for module-specific columns:

```python
from db.helpers import timestamps_triggers, drop_timestamps_triggers

def upgrade() -> None:
    op.create_table(
        "<module>s",
        # --- base columns from BaseModel (keep in sync with db/base_model.py) ---
        <columns derived from reading db/base_model.py>,
        # --- module-specific columns (fill these in) ---
        # sa.Column("name", sa.String(150), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uid"),
    )
    op.create_index("ix_<module>s_uid", "<module>s", ["uid"])
    op.create_index("ix_<module>s_is_deleted", "<module>s", ["is_deleted"])
    for sql in timestamps_triggers("<module>s"):
        op.execute(sql)

def downgrade() -> None:
    for sql in drop_timestamps_triggers("<module>s"):
        op.execute(sql)
    op.drop_table("<module>s")
```

Then tell the developer:

> Base columns filled in from `db/base_model.py`. Add your module-specific columns above the `PrimaryKeyConstraint` line, then run `make migrate`.
> Share your field list or schema and I'll write the columns for you.

---

## QA checks after scaffolding

- [ ] All files are under 150 lines.
- [ ] No function exceeds 30 lines.
- [ ] Router is registered in `main.py`.
- [ ] Model is imported in `alembic/env.py`.
- [ ] Every route has an auth dependency.
- [ ] Migration generated with base columns from `db/base_model.py` and placeholder for module-specific columns.
- [ ] `ruff check .` passes.
