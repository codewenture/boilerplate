# Developer Guide

Complete reference for building with this boilerplate.

---

## Project Structure

```
config/       Settings and DB config (no business logic)
core/         Framework-level utilities — copy unchanged across projects
  auth/       JWT, bcrypt, FastAPI auth dependencies
  http/       Exceptions, middleware, response envelope, base schema
  services/   Email, file storage
  utils/      Pagination, transformer base
db/           SQLAlchemy engine, base models, generic repository, session
src/          All project-specific code
  <module>/   models · repositories · services · schemas · controllers · transformers
  permissions.py  Permission constants and role map (edit per project)
alembic/      Migrations only
deploy/       Dockerfile, docker-compose files
scripts/      Operational scripts (deploy, seed)
docs/         Developer documentation
```

### core vs src boundary

`core/` is the engine — it must never import from `src/`.
`src/` is the project — all business logic, domain models, and routes live here.

---

## Adding a New Module

Use the Claude Code command:

```
/new-module <name>
```

This scaffolds the full directory under `src/<name>/` following the `src/account/` reference pattern. Manual structure:

```
src/<module>/
├── __init__.py
├── models/<module>.py          SQLAlchemy ORM — table definition only
├── repositories/<module>.py    Data access — all DB queries here
├── services/<module>.py        Business logic — raises AppExceptions
├── schemas/
│   ├── request.py              Pydantic input schemas
│   └── response.py             Pydantic output schemas (optional)
├── controllers/<module>.py     FastAPI router — thin, calls service only
└── transformers.py             ORM model → response dict
```

After scaffolding:

1. Register the router in `main.py`
2. Import the model in `alembic/env.py`
3. Run `make migration msg="create <module>s table"`

---

## Layer Rules

| Layer | Calls | Raises |
|---|---|---|
| Controller | Service | — (delegates to service) |
| Service | Repository | `AppException` subclasses |
| Repository | DB | Nothing (returns `None` / empty list) |

Never skip layers. Controllers do not query the DB directly.

---

## Database

### Multi-driver setup

Set `DB_DRIVER` in your `.env` to switch databases. No ORM code changes needed.

| Driver | Async | Sync (Alembic) |
|---|---|---|
| `mysql` | aiomysql | pymysql |
| `postgres` | asyncpg | psycopg2 |
| `sqlite` | aiosqlite | sqlite3 |

Install the matching driver:

```bash
make install DB=mysql     # or postgres / sqlite
uv sync --extra mysql     # if using uv
```

Set `DB_ENABLED=false` to run without any database (auth dependencies that call `get_db` will raise at request time).

### Base models

```python
from db.base_model import BaseModel, BaseDetailModel

class Product(BaseModel):          # full entity: id, uid, status, is_deleted, timestamps
    __tablename__ = "products"
    name: Mapped[str] = mapped_column(String(150))

class ProductDetail(BaseDetailModel):  # child row: id, timestamps only
    __tablename__ = "product_details"
```

- Never set `created_at` / `updated_at` in application code — DB triggers handle them.
- Soft-delete with `is_deleted=True`. Never hard-delete unless explicitly required.

### Migrations

```
/new-migration <description>    # Claude Code command
make migration msg="<desc>"     # manual
make migrate                    # apply
make downgrade                  # roll back one
make history                    # view history
```

Every migration that creates a table must call `timestamps_triggers()`:

```python
from db.helpers import timestamps_triggers, drop_timestamps_triggers

def upgrade() -> None:
    op.create_table("products", ...)
    for sql in timestamps_triggers("products"):
        op.execute(sql)

def downgrade() -> None:
    for sql in drop_timestamps_triggers("products"):
        op.execute(sql)
    op.drop_table("products")
```

---

## Auth Patterns

```python
from core.auth.dependencies import get_current_user, require_role, require_api_key_or_jwt
from core.auth.permissions import require_permission
from src.permissions import Permission

# Any authenticated user
_ = Depends(get_current_user)

# Restrict to specific roles
_ = Depends(require_role("admin", "super_admin"))

# Fine-grained permission check
_ = Depends(require_permission(Permission.REPORT_EXPORT))

# Service-to-service: accepts X-API-Key header OR Bearer JWT
_ = Depends(require_api_key_or_jwt)
```

Add permissions in `src/permissions.py` only. Never hardcode role checks in services.

---

## Schemas

Always inherit from `BaseSchema` — never from Pydantic's `BaseModel` directly.

```python
from core.http.schemas import BaseSchema

class CreateProductRequest(BaseSchema):
    name: str
    details: ProductDetailsSchema   # nested schema, not dict
```

**Rule:** use a nested `BaseSchema` subclass for any field with known keys. Use `dict` only for truly free-form data. `alias_generator=to_camel` only applies to declared model fields — keys inside a plain `dict` are never converted.

---

## Transformers

Transformers convert ORM models into response dicts. They are the **only** place this conversion happens — never do it in controllers or services.

### Writing a transformer

```python
# src/product/transformers.py
from core.utils.transformer import Transformer


class ProductTransformer(Transformer):
    async def transform(self, obj) -> dict:
        return {
            "id": obj.uid,
            "name": obj.name,
            "createdAt": obj.created_at,
            "updatedAt": obj.updated_at,
        }


product_transformer = ProductTransformer()
```

- Define one module-level singleton (e.g. `product_transformer`).
- `transform()` is the only method you implement — the base class provides the rest.

### Using a transformer in a controller

```python
# Single item
return ApiResponse.success(await product_transformer.item(product))

# List
return ApiResponse.success(await product_transformer.collection_list(products))

# Paginated (from repo.paginate())
return ApiResponse.paginated(await product_transformer.collection(page))
```

| Method | Input | Output |
|---|---|---|
| `item(model)` | Single ORM model | `dict` |
| `collection_list(models)` | `list` of ORM models | `list[dict]` |
| `collection(page)` | Paginated dict from `repo.paginate()` | Paginated dict with `records` transformed |

---

## Response Pattern

```python
from core.http.response import ApiResponse

return ApiResponse.success(data)
return ApiResponse.paginated(page_dict)   # from repo.paginate()
```

All responses are camelCase JSON via `CamelJSONResponse`. Never return raw dicts or ORM models from controllers.

---

## Exceptions

### Available exceptions

| Class | Status | Default message | When to use |
|---|---|---|---|
| `BadRequestException` | 400 | Bad request | Malformed input that Pydantic didn't catch |
| `UnauthorizedException` | 401 | Unauthorized | Missing or invalid token |
| `ForbiddenException` | 403 | Forbidden | Valid token, insufficient permission |
| `NotFoundException` | 404 | Not found | Resource doesn't exist |
| `ConflictException` | 409 | Conflict | Duplicate / unique constraint violation |
| `ValidationException` | 422 | Validation error | Business-level validation failure |

```python
from core.http.exceptions import (
    NotFoundException, ConflictException,
    BadRequestException, ForbiddenException,
    UnauthorizedException, ValidationException,
)
```

### Raising directly

```python
raise NotFoundException("Product not found")
raise ConflictException("Email already registered")
```

### Conditional helpers — `raise_if` / `raise_unless`

Every exception class inherits these two classmethods from `AppException`:

```python
# raise_if — raise when condition is truthy
NotFoundException.raise_if(not product, "Product not found")
ConflictException.raise_if(exists, "Email already taken")

# raise_unless — raise when condition is falsy
ForbiddenException.raise_unless(user.active, "Account is inactive")
NotFoundException.raise_unless(product, "Product not found")
```

Both accept an optional message. If omitted, the exception's default message is used.

### Rules

- Services raise `AppException` subclasses. **Never raise `HTTPException` inside a service.**
- Repositories never raise exceptions — they return `None` or empty lists.
- Auth errors (401/403) always send a generic message to the client. Real reason is logged server-side only.

---

## Logging

Configured in `config/logging.py`, called once at startup via `setup_logging()` in `main.py`.

- Console + rotating file (`logs/app.log`, 5 MB, 2 backups)
- `RequestLoggingMiddleware` logs all requests: INFO for 2xx, WARNING with masked body/headers for 4xx/5xx
- Sensitive keys (`password`, `token`, `api_key`, etc.) are masked automatically

Never add request/response logging inside services or controllers — the middleware handles it.

---

## Permissions

Edit `src/permissions.py` for every new project:

```python
class Permission:
    REPORT_EXPORT = "report:export"
    PRODUCT_WRITE = "product:write"

ROLE_PERMISSIONS = {
    "super_admin": ["*"],
    "admin": ["*"],
    "user": ["report:export"],
}
```

---

## Makefile Reference

| Command | Description |
|---|---|
| `make install` | Install deps + MySQL driver |
| `make install DB=postgres` | Install deps + PostgreSQL driver |
| `make run` | Dev server with reload |
| `make run-prod` | Production server (4 workers) |
| `make migrate` | Apply all pending migrations |
| `make downgrade` | Roll back one migration |
| `make migration msg="..."` | Generate a new migration |
| `make history` | View migration history |
| `make lint` | Run ruff check |
| `make lint-fix` | Run ruff check --fix |
| `make format` | Run ruff format |
| `make docker-dev` | Local dev with live reload |
| `make docker-up` | Production Docker build |
| `make deploy` | Multi-instance deploy script |
| `make fernet-key` | Generate a Fernet encryption key |

---

## Environment Files

| File | Used for |
|---|---|
| `.env.local` | Local development |
| `.env.prod` | Production |
| `.env.test` | Test runs |
| `.env.example` | Template — commit this, never the others |

---

## Claude Code Commands

| Command | Description |
|---|---|
| `/new-module <name>` | Scaffold a complete module (model → repo → service → schema → controller) |
| `/new-migration <desc>` | Generate and fill an Alembic migration |

Rules enforced automatically via `CLAUDE.md`: 150-line file limit, 30-line function limit, no direct main/master commits, no wildcard imports.
