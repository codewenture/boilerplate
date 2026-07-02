"""Alembic environment configuration.

- Uses sync URL from config.db — no hardcoded credentials.
- Imports all models via their module so autogenerate detects schema changes.
- Add every new model module to the imports section below.
"""

import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from config.db import get_db_settings
from db.database import Base

# ---------------------------------------------------------------------------
# Guard: refuse to run if DB is disabled
# ---------------------------------------------------------------------------
_db = get_db_settings()
if not _db.DB_ENABLED:
    print("DB_ENABLED=false — skipping Alembic migrations.")
    sys.exit(0)

# ---------------------------------------------------------------------------
# Import all models here so Alembic's autogenerate can detect them.
# Add a new import line each time you create a new model module.
# ---------------------------------------------------------------------------
import src.account.models.account  # noqa: F401, E402

# ---------------------------------------------------------------------------
# Alembic config
# ---------------------------------------------------------------------------
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Override sqlalchemy.url from settings — no hardcoding in alembic.ini
config.set_main_option("sqlalchemy.url", _db.sync_url)

target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    """Run migrations without a live DB connection (generates SQL script)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live DB connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
