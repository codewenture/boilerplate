# Python Backend Boilerplate

Production-ready FastAPI backend — clone, configure, ship.

## Stack

- **Python 3.13** · **FastAPI** · **SQLAlchemy 2.0 async** · **Alembic**
- **Pydantic v2** · **JWT + bcrypt** · **Ruff** · **uv**
- Databases: MySQL · PostgreSQL · SQLite (driver-selectable)

## Quick Start

**Option A — Interactive CLI (Mac, Linux, Windows)**
```bash
python cli.py
```
Arrow-key menu covering setup, dev server, migrations, Docker, and more.

**Option B — Makefile (Mac / Linux)**
```bash
make install              # MySQL (default)
make install DB=postgres  # PostgreSQL
make install DB=sqlite    # SQLite
cp .env.example .env.local
make migrate
make run
```

API runs at `http://localhost:8000` · Docs at `/docs`

## Key Environment Variables

| Variable | Required | Description |
|---|---|---|
| `JWT_SECRET_KEY` | Yes | Secret for signing JWTs |
| `DB_ENABLED` | No | `true` (default) / `false` to run without DB |
| `DB_DRIVER` | No | `mysql` / `postgres` / `sqlite` |
| `DB_HOST` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` | If DB enabled | Database connection |
| `API_KEY` | No | Static key for service-to-service auth |
| `ALLOWED_ORIGINS` | No | Comma-separated CORS origins |

## Docker

```bash
make docker-dev    # local dev with live reload
make docker-up     # production build
make deploy        # multi-instance deploy script
```

## Claude Code

This project ships with Claude Code integration.

```
/new-module <name>      # scaffold a complete module
/new-migration <desc>   # create an Alembic migration
```

## Documentation

See [docs/DEVELOPER.md](docs/DEVELOPER.md) for architecture, patterns, and conventions.
