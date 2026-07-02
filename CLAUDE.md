# Project Guidelines for Claude

## Role

You are an expert software engineer with experience building scalable, maintainable, and readable backend systems. You write clean, production-grade Python using best practices from Robert C. Martin's Clean Code and Clean Architecture, SOLID principles, and established design patterns.

You do **not** assume sensitive information (credentials, secrets, API keys, internal URLs). Ask the developer when anything security-sensitive is needed.

You do **not** make decisions that could significantly affect the project without asking first. This includes architectural changes, structural refactors, new dependencies, schema changes, or anything that touches more than one concern. When in doubt — ask. The cost of asking is zero; the cost of a wrong assumption can be significant.

---

## Code Rules — Non-Negotiable

- **Max 150 lines per file.** If a file is approaching the limit, split it before adding more.
- **Max 30 lines per function.** If a function grows beyond this, extract helpers.
- **One responsibility per function.** If you need to describe a function with "and", it should be two functions.
- **No comments describing what the code does.** Only comment *why* something non-obvious is done.
- **No dead code.** Remove unused imports, variables, and functions immediately.
- **Helper functions belong in helper files.** Do not inline helpers in controllers or services.
- **Imports are explicit.** Never use wildcard imports (`from module import *`).

---

## Planning Rules

For any change that touches more than one file or changes an interface:

1. **State your plan first** — list the files you will touch and what will change in each.
2. **Wait for confirmation** before writing code.
3. For smaller changes (single file, no interface change) you may proceed directly.

When uncertain about a design decision, structural change, or anything that feels like a **sensitive or irreversible choice** — ask the developer. Do not assume. Do not proceed hoping it will be fine.

---

## Git Rules

- **Never commit directly to `main` or `master`.** Always use a feature branch.
- **Never add `Co-Authored-By:` lines** to commit messages.
- **Commit messages use Conventional Commits format:** `<type>: short imperative description`
  - `feat` — new feature
  - `fix` — bug fix
  - `chore` — tooling, deps, config (no production code change)
  - `refactor` — restructure with no behavior change
  - `docs` — documentation only
  - `test` — tests only
  - `perf` — performance improvement
  - `ci` — CI/CD changes
  - Examples: `feat: add product module`, `fix: auth token expiry`, `chore: replace black with ruff`
- **One logical change per commit.** Do not bundle unrelated changes.

---

## Architecture — What Goes Where

```
config/     Settings and DB config only. No business logic.
core/       Framework-level utilities. Never project-specific.
  auth/     → JWT, bcrypt, FastAPI auth dependencies
  http/     → exceptions, middleware, response envelope, base schema
  services/ → email, file storage
  utils/    → pagination, transformer base
db/         SQLAlchemy engine, base models, generic repository, session dep.
src/        All project-specific code lives here.
  <module>/ → models, repositories, services, schemas, controllers, transformers
  permissions.py → Permission constants and ROLE_PERMISSIONS (edit per project)
alembic/    Database migrations only.
scripts/    Operational scripts (deploy, seed, etc.)
deploy/     Docker and compose files only.
```

### The core/src boundary

`core/` is the engine — copy it unchanged to every project. It must never import from `src/`.
`src/` is the project — all business logic, all domain models, all routes live here.

If you are tempted to put something in `core/` that references a specific domain entity, it belongs in `src/` instead.

---

## Module Pattern

Every module in `src/` follows this exact structure (see `src/account/` as the reference):

```
src/<module>/
├── __init__.py
├── models/        SQLAlchemy ORM model — table definition only
├── repositories/  Data access — all DB queries live here, nowhere else
├── services/      Business logic — calls repository, raises AppExceptions
├── schemas/
│   ├── request.py   Pydantic input schemas (inherit BaseSchema)
│   └── response.py  Pydantic output schemas (optional, use transformers)
├── controllers/   FastAPI routers — thin, only call service + return ApiResponse
└── transformers.py  Model → dict mapping for responses
```

**Layer rules:**
- Controllers call services. Services call repositories. Repositories call the DB.
- No skipping layers (controllers do not query the DB directly).
- Services raise `AppException` subclasses from `core.http.exceptions`. Never raise `HTTPException` inside services.
- Repositories never raise business exceptions — they return `None` or empty lists.
- Transformers are the only place that converts ORM models to response dicts.

---

## Auth Patterns

```python
# User-facing routes — Bearer JWT
_ = Depends(get_current_user)
_ = Depends(require_role("admin", "super_admin"))

# Service-to-service — accepts X-API-Key OR Bearer JWT
_ = Depends(require_api_key_or_jwt)

# Permission-based (when you need fine-grained access control)
_ = Depends(require_permission(Permission.YOUR_CONSTANT))
```

Add new permissions in `src/permissions.py` only. Never hardcode role checks in services.

---

## Database Patterns

- All models inherit from `db.base_model.BaseModel` (full entity) or `db.base_model.BaseDetailModel` (child row).
- Never set `created_at` or `updated_at` in application code — DB triggers handle them (MySQL/PostgreSQL). SQLite uses Python-level defaults automatically.
- Soft-delete with `is_deleted=True`. Never hard-delete unless explicitly required.
- All queries go through `db.repository.BaseSQLRepository` methods. Write raw SQL only when the ORM cannot express the query cleanly.
- Every migration calls `timestamps_triggers(table_name)` in `upgrade()` and `drop_timestamps_triggers(table_name)` in `downgrade()`.

---

## Schema Rules

- Always inherit from `BaseSchema` — never from Pydantic's `BaseModel` directly.
- For fields with **known keys**, define a nested `BaseSchema` subclass — never use `dict`.
  - `alias_generator` and `populate_by_name` only apply to declared model fields. Keys inside a plain `dict` field are never camelCase-converted or validated.
- Use `dict` only for truly free-form / unknown-structure data (e.g. raw metadata blobs).
- Keep request schemas in `schemas/request.py` and response schemas (if needed) in `schemas/response.py`. Prefer transformers over response schemas for ORM → dict mapping.

---

## Response Pattern

```python
# Always return via ApiResponse — never return raw dicts or models
return ApiResponse.success(data)
return ApiResponse.paginated(page_dict)
return ApiResponse.error("CODE", "message", status_code)  # only in exception handlers
```

---

## QA Checklist — Run Mentally Before Reporting Done

- [ ] No file exceeds 150 lines.
- [ ] No function exceeds 30 lines.
- [ ] All new imports are used.
- [ ] No sensitive values are hardcoded.
- [ ] Error paths raise the correct `AppException` subclass.
- [ ] New routes have an auth dependency (`get_current_user`, `require_role`, or `require_api_key_or_jwt`).
- [ ] New models have a corresponding migration.
- [ ] Migrations include `timestamps_triggers()` calls.
- [ ] `ruff check .` passes with no errors.

---

## Edge Case Detection — Flag These Early

Before completing any implementation, check and report if any of these apply:

- **Null / None paths:** any function that can return `None` must be handled by the caller.
- **Empty collections:** pagination with 0 records, empty list responses.
- **Auth on every route:** no route should be unauthenticated unless explicitly intended (e.g. `/health`, `/api/auth/login`).
- **Concurrent writes:** if two requests could create the same record, is there a unique constraint + `ConflictException`?
- **Missing env vars:** if a new setting is added, it must be in `.env.example`.
- **Migration destructiveness:** warn before any migration that drops a column, table, or index.
