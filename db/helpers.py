"""Database migration helpers — driver-aware timestamp trigger generators.

Generates the correct CREATE TRIGGER SQL for the active DB_DRIVER.
Used inside Alembic migration files via op.execute().

Usage in a migration
--------------------
    from db.helpers import timestamps_triggers, drop_timestamps_triggers

    def upgrade() -> None:
        # ... create table ...
        for sql in timestamps_triggers("users"):
            op.execute(sql)

    def downgrade() -> None:
        for sql in drop_timestamps_triggers("users"):
            op.execute(sql)

Driver behaviour
----------------
  mysql    → BEFORE INSERT / BEFORE UPDATE triggers using UTC_TIMESTAMP(6)
  postgres → PL/pgSQL function + BEFORE INSERT OR UPDATE trigger using NOW() AT TIME ZONE 'UTC'
  sqlite   → No triggers generated; timestamps use Python-level defaults from BaseModel
"""

from config.db import get_db_settings


def timestamps_triggers(table_name: str, driver: str | None = None) -> list[str]:
    """Return CREATE TRIGGER SQL matched to the active (or given) DB driver."""
    if driver is None:
        driver = get_db_settings().DB_DRIVER

    if driver == "postgres":
        return _postgres_triggers(table_name)
    if driver == "sqlite":
        return []
    return _mysql_triggers(table_name)


def drop_timestamps_triggers(table_name: str, driver: str | None = None) -> list[str]:
    """Return DROP TRIGGER SQL for downgrade, matched to the active (or given) DB driver."""
    if driver is None:
        driver = get_db_settings().DB_DRIVER

    if driver == "postgres":
        return [
            f"DROP TRIGGER IF EXISTS {table_name}_set_timestamps ON {table_name};",
            f"DROP FUNCTION IF EXISTS {table_name}_timestamps_fn();",
        ]
    if driver == "sqlite":
        return []
    return [
        f"DROP TRIGGER IF EXISTS {table_name}_set_created_at;",
        f"DROP TRIGGER IF EXISTS {table_name}_set_updated_at;",
    ]


# ── MySQL ─────────────────────────────────────────────────────────────────────

def _mysql_triggers(table_name: str) -> list[str]:
    return [
        f"DROP TRIGGER IF EXISTS {table_name}_set_created_at;",
        f"DROP TRIGGER IF EXISTS {table_name}_set_updated_at;",
        f"""
        CREATE TRIGGER {table_name}_set_created_at
        BEFORE INSERT ON `{table_name}`
        FOR EACH ROW
        BEGIN
            SET NEW.created_at = UTC_TIMESTAMP(6);
            SET NEW.updated_at = UTC_TIMESTAMP(6);
        END;
        """,
        f"""
        CREATE TRIGGER {table_name}_set_updated_at
        BEFORE UPDATE ON `{table_name}`
        FOR EACH ROW
        BEGIN
            SET NEW.updated_at = UTC_TIMESTAMP(6);
        END;
        """,
    ]


# ── PostgreSQL ────────────────────────────────────────────────────────────────

def _postgres_triggers(table_name: str) -> list[str]:
    fn = f"{table_name}_timestamps_fn"
    return [
        f"DROP TRIGGER IF EXISTS {table_name}_set_timestamps ON {table_name};",
        f"DROP FUNCTION IF EXISTS {fn}();",
        f"""
        CREATE OR REPLACE FUNCTION {fn}()
        RETURNS TRIGGER AS $$
        BEGIN
            IF TG_OP = 'INSERT' THEN
                NEW.created_at = (NOW() AT TIME ZONE 'UTC');
            END IF;
            NEW.updated_at = (NOW() AT TIME ZONE 'UTC');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """,
        f"""
        CREATE TRIGGER {table_name}_set_timestamps
        BEFORE INSERT OR UPDATE ON {table_name}
        FOR EACH ROW EXECUTE FUNCTION {fn}();
        """,
    ]
